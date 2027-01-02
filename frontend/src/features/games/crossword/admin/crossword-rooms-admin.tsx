"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Eye, EyeOff, Plus, RefreshCw, Trash2, Upload, Volume2 } from "lucide-react";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminSelect, AdminTextarea } from "@/components/admin/admin-ui";
import {
  addWord, createRoom, cwErrorMessage, deleteRoom, deleteWord, deleteWordAudio, explainIssue, getRoomDetail, listTracks, patchRoom, patchWord, publishRoom, regenerateLayout, unpublishRoom,
  uploadBackground, uploadWordAudio, type AdminGrid, type AdminOverview, type AdminRoom, type AdminRoomDetail, type AdminWord, type RoomInput, type WordInput,
} from "@/features/admin/services/crossword-admin-service";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

const muted = "text-sm text-[var(--admin-text-secondary)]";
const label = "mb-1 block text-xs font-medium text-[var(--admin-text-secondary)]";
const KINDS: AdminWord["kind"][] = ["noun", "verb", "adjective", "phrase", "adverb"];
const SCENE_NAMES: Record<string, string> = { get berlin() { return tx("Berlin"); }, get muenchen() { return tx("München"); }, get hamburg() { return tx("Hamburg"); }, get koeln() { return tx("Köln"); }, get frankfurt() { return tx("Frankfurt"); }, get dresden() { return tx("Dresden"); }, get leipzig() { return tx("Leipzig"); }, get stuttgart() { return tx("Stuttgart"); }, get nuernberg() { return tx("Nürnberg"); }, get heidelberg() { return tx("Heidelberg"); },
  get paris() { return tx("Paris"); }, get lyon() { return tx("Lyon"); }, get marseille() { return tx("Marseille"); }, get nizza() { return tx("Nizza"); }, get strassburg() { return tx("Straßburg"); }, get bordeaux() { return tx("Bordeaux"); }, get toulouse() { return tx("Toulouse"); }, get lille() { return tx("Lille"); }, get nantes() { return tx("Nantes"); }, get cannes() { return tx("Cannes"); } };

/** Städte: list, editor (data, background, music), vocabulary, crossword preview / regeneration / validation and the draft → published workflow. */
export default function RoomsAdmin({ overview }: { overview: AdminOverview }) {
  const qc = useQueryClient();
  const [openId, setOpenId] = useState<string | null>(null);
  const [number, setNumber] = useState("");
  const [city, setCity] = useState("");
  const [part, setPart] = useState(1);
  const [msg, setMsg] = useState<string | null>(null);
  const refresh = () => qc.invalidateQueries({ queryKey: ["admin-crossword"] });
  const parts = overview.parts ?? [{ part: 1, country: tx("Deutschland"), level: "A1", words_per_room: 6 }];

  const create = useMutation({
    mutationFn: () => createRoom({ number: Number(number), city: city.trim(), title: city.trim(), part }),
    onSuccess: (d) => { setNumber(""); setCity(""); setMsg(null); setOpenId(d.room.id); void refresh(); },
    onError: (e) => setMsg(cwErrorMessage(e, tx("Stadt konnte nicht angelegt werden."))),
  });
  const nextNumber = Math.max(0, ...overview.rooms.map((r) => r.number)) + 1;

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,20rem)_minmax(0,1fr)]" data-testid="admin-crossword-rooms">
      <div className="space-y-3">
        <AdminCard className="space-y-2">
          <h2 className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Neue Stadt (Entwurf)")}</h2>
          <div className="grid grid-cols-[5rem_1fr] gap-2">
            <AdminInput type="number" min={1} max={99} placeholder={String(nextNumber)} value={number} onChange={(e) => setNumber(e.target.value)} aria-label={tx("Nummer")} data-testid="cw-new-number" />
            <AdminInput placeholder={tx("Stadtname")} maxLength={60} value={city} onChange={(e) => setCity(e.target.value)} aria-label={tx("Stadt")} data-testid="cw-new-city" />
          </div>
          {parts.length > 1 && (
            <AdminSelect value={String(part)} onChange={(e) => setPart(Number(e.target.value))} aria-label={tx("Teil")} data-testid="cw-new-part">
              {parts.map((p) => <option key={p.part} value={p.part}>{tx("Teil {0}: {1} ({2}, {3} Wörter)", p.part, p.country, p.level, p.words_per_room)}</option>)}
            </AdminSelect>
          )}
          <AdminButton size="sm" disabled={!city.trim() || !Number(number) || create.isPending || overview.rooms.length >= overview.limits.max_rooms} onClick={() => create.mutate()} data-testid="cw-new-create">
            <Plus size={14} />{" "}{tx("Anlegen")}
          </AdminButton>
          {msg && <p className="text-xs text-[var(--admin-danger)]" role="alert">{msg}</p>}
        </AdminCard>
        <ul className="space-y-1.5" data-testid="cw-room-admin-list">
          {overview.rooms.map((r) => (
            <li key={r.id}>
              <button type="button" onClick={() => setOpenId(r.id)} data-testid={`cw-room-row-${r.number}`}
                      className={cn("flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm ring-1 transition",
                        openId === r.id ? "bg-[var(--admin-primary)]/10 ring-[var(--admin-primary)]" : "bg-[var(--admin-card)] ring-[var(--admin-border)] hover:bg-[var(--admin-hover)]")}>
                <span className="w-6 shrink-0 font-bold text-[var(--admin-text-muted)]">{r.number}</span>
                <span className="min-w-0 flex-1 truncate font-medium text-[var(--admin-text-primary)]">{r.city}</span>
                <span className="text-xs text-[var(--admin-text-muted)]">{r.words_active}/{r.words_needed}</span>
                {r.status === "published" ? <Eye size={15} className="text-emerald-500" aria-label={tx("veröffentlicht")} /> : <EyeOff size={15} className="text-[var(--admin-text-muted)]" aria-label={tx("Entwurf")} />}
                {r.errors.length > 0 && <AlertTriangle size={15} className="text-[var(--admin-warning)]" aria-label={tx("Probleme")} />}
              </button>
            </li>
          ))}
        </ul>
      </div>
      <div>{openId ? <RoomEditor key={openId} id={openId} overview={overview} onGone={() => setOpenId(null)} /> : <AdminCard><p className={muted}>{tx("Wähle links eine Stadt.")}</p></AdminCard>}</div>
    </div>
  );
}

function RoomEditor({ id, overview, onGone }: { id: string; overview: AdminOverview; onGone: () => void }) {
  const qc = useQueryClient();
  const detail = useQuery({ queryKey: ["admin-crossword", "room", id], queryFn: () => getRoomDetail(id) });
  const tracks = useQuery({ queryKey: ["admin-crossword", "tracks"], queryFn: listTracks });
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const picker = useRef<HTMLInputElement>(null);

  const done = (d: AdminRoomDetail | unknown, text: string) => {
    if (d && typeof d === "object" && "room" in d) qc.setQueryData(["admin-crossword", "room", id], d);
    void qc.invalidateQueries({ queryKey: ["admin-crossword"] });
    void qc.invalidateQueries({ queryKey: ["crossword-home"] });
    setMsg({ ok: true, text });
  };
  const fail = (e: unknown) => setMsg({ ok: false, text: cwErrorMessage(e, tx("Aktion fehlgeschlagen.")) });

  const save = useMutation({ mutationFn: (data: RoomInput) => patchRoom(id, data), onSuccess: (d) => done(d, tx("Gespeichert.")), onError: fail });
  const regen = useMutation({ mutationFn: () => regenerateLayout(id), onSuccess: (d) => done(d, tx("Gitter neu erzeugt.")), onError: fail });
  const publish = useMutation({ mutationFn: () => publishRoom(id), onSuccess: (d) => done(d, tx("Veröffentlicht – Lernende sehen die Stadt jetzt.")), onError: fail });
  const unpublish = useMutation({ mutationFn: () => unpublishRoom(id), onSuccess: (d) => done(d, tx("Zurück im Entwurf.")), onError: fail });
  const bg = useMutation({ mutationFn: (f: File) => uploadBackground(id, f), onSuccess: (d) => done(d, tx("Hintergrund hochgeladen.")), onError: fail });
  const remove = useMutation({ mutationFn: () => deleteRoom(id), onSuccess: () => { void qc.invalidateQueries({ queryKey: ["admin-crossword"] }); onGone(); }, onError: (e) => { setConfirmDelete(false); fail(e); } });

  if (detail.isLoading) return <AdminCard><p className={muted}>{tx("Lädt…")}</p></AdminCard>;
  if (detail.isError || !detail.data) return <AdminCard><p className="text-sm text-[var(--admin-danger)]">{tx("Konnte nicht geladen werden.")}</p></AdminCard>;
  const { room, words, grid } = detail.data;
  const busy = save.isPending || regen.isPending || publish.isPending || unpublish.isPending || bg.isPending;

  return (
    <div className="space-y-4" data-testid="cw-room-editor" data-room={room.number}>
      <AdminCard className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-bold text-[var(--admin-text-primary)]">{room.number}. {room.city}</h2>
          <span className="rounded bg-[var(--admin-hover)] px-2 py-0.5 text-xs font-semibold text-[var(--admin-text-secondary)]" data-testid="cw-room-part">{tx("Teil {0} · {1} Wörter", room.part, room.words_needed)}</span>
          <span className={cn("rounded px-2 py-0.5 text-xs font-semibold", room.status === "published" ? "bg-emerald-500/15 text-emerald-500" : "bg-[var(--admin-hover)] text-[var(--admin-text-secondary)]")} data-testid="cw-room-status">
            {room.status === "published" ? tx("Veröffentlicht") : tx("Entwurf")}
          </span>
          <span className="flex-1" />
          {room.status === "draft" ? (
            <AdminButton size="sm" disabled={busy || !room.publishable} onClick={() => publish.mutate()} data-testid="cw-publish"><Eye size={14} />{" "}{tx("Veröffentlichen")}</AdminButton>
          ) : (
            <AdminButton size="sm" variant="secondary" disabled={busy} onClick={() => unpublish.mutate()} data-testid="cw-unpublish"><EyeOff size={14} />{" "}{tx("Zurückziehen")}</AdminButton>
          )}
        </div>
        <Checks room={room} />
        {msg && <p className={cn("text-sm", msg.ok ? "text-emerald-500" : "text-[var(--admin-danger)]")} role="status" data-testid="cw-room-msg">{msg.text}</p>}
      </AdminCard>

      <RoomForm room={room} scenes={overview.scenes} rooms={overview.rooms} busy={busy} tracks={tracks.data?.items ?? []} onSave={(d) => save.mutate(d)}
                onPickFile={() => picker.current?.click()} />
      <input ref={picker} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" data-testid="cw-bg-file"
             onChange={(e) => { const f = e.target.files?.[0]; if (f) bg.mutate(f); e.target.value = ""; }} />

      <AdminCard className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Kreuzworträtsel-Vorschau")}</h3>
          <AdminButton size="sm" variant="secondary" disabled={busy || room.words_active < 2} onClick={() => regen.mutate()} data-testid="cw-regenerate"><RefreshCw size={14} />{" "}{tx("Gitter neu erzeugen")}</AdminButton>
        </div>
        {grid ? <GridPreview grid={grid} /> : <p className={muted}>{tx("Kein Gitter: Es braucht mindestens 2 aktive Wörter.")}</p>}
      </AdminCard>

      <Words room={room} words={words} onChange={(d, t) => done(d, t)} onError={fail} />

      <AdminCard>
        {!confirmDelete ? (
          <AdminButton variant="ghost" size="sm" onClick={() => setConfirmDelete(true)} data-testid="cw-room-delete"><Trash2 size={14} />{" "}{tx("Stadt löschen")}</AdminButton>
        ) : (
          <div className="flex flex-wrap items-center gap-2 text-sm text-[var(--admin-danger)]">
            {tx("Stadt und Wörter wirklich löschen? Städte mit Lernverlauf lassen sich nicht löschen – zurückziehen genügt dann.")}
            <AdminButton size="sm" variant="danger" disabled={remove.isPending} onClick={() => remove.mutate()} data-testid="cw-room-delete-confirm">{tx("Ja, löschen")}</AdminButton>
            <AdminButton size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>{tx("Abbrechen")}</AdminButton>
          </div>
        )}
      </AdminCard>
    </div>
  );
}

function Checks({ room }: { room: AdminRoom }) {
  if (!room.errors.length && !room.warnings.length) {
    return <p className="flex items-center gap-1.5 text-sm text-emerald-500" data-testid="cw-checks-ok"><CheckCircle2 size={15} />{" "}{tx("Alle Prüfungen bestanden – die Stadt ist veröffentlichbar.")}</p>;
  }
  return (
    <div className="space-y-1" data-testid="cw-checks">
      {room.errors.map((e) => <p key={e} className="flex items-start gap-1.5 text-sm text-[var(--admin-danger)]" data-testid="cw-check-error"><AlertTriangle size={15} className="mt-0.5 shrink-0" /> {explainIssue(e)}</p>)}
      {room.warnings.map((e) => <p key={e} className="flex items-start gap-1.5 text-sm text-[var(--admin-warning)]" data-testid="cw-check-warning"><AlertTriangle size={15} className="mt-0.5 shrink-0" /> {explainIssue(e)}</p>)}
    </div>
  );
}

function RoomForm({ room, scenes, rooms, tracks, busy, onSave, onPickFile }: {
  room: AdminRoom; scenes: string[]; rooms: AdminRoom[]; tracks: { id: string; title: string }[]; busy: boolean; onSave: (d: RoomInput) => void; onPickFile: () => void;
}) {
  const [f, setF] = useState({
    number: String(room.number), city: room.city, title: room.title, theme: room.theme ?? "", intro_de: room.intro_de ?? "", intro_uz: room.intro_uz ?? "",
    unlock_after: room.unlock_after == null ? "" : String(room.unlock_after), background_key: room.background_key ?? "", music_track_id: room.music_track_id ?? "", is_enabled: room.is_enabled,
  });
  const set = (k: keyof typeof f, v: string | boolean) => setF((p) => ({ ...p, [k]: v }));
  const isUpload = f.background_key.startsWith("upload:");
  return (
    <AdminCard className="space-y-3" >
      <h3 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Stadt & Hintergrund")}</h3>
      <div className="grid gap-3 sm:grid-cols-4" data-testid="cw-room-form">
        <div><span className={label}>{tx("Nummer")}</span><AdminInput type="number" min={1} max={99} value={f.number} onChange={(e) => set("number", e.target.value)} aria-label={tx("Nummer")} /></div>
        <div className="sm:col-span-3"><span className={label}>{tx("Stadt")}</span><AdminInput maxLength={60} value={f.city} onChange={(e) => set("city", e.target.value)} aria-label={tx("Stadt")} data-testid="cw-f-city" /></div>
        <div className="sm:col-span-2"><span className={label}>{tx("Titel")}</span><AdminInput maxLength={80} value={f.title} onChange={(e) => set("title", e.target.value)} aria-label={tx("Titel")} /></div>
        <div className="sm:col-span-2"><span className={label}>{tx("Thema")}</span><AdminInput maxLength={80} value={f.theme} onChange={(e) => set("theme", e.target.value)} aria-label={tx("Thema")} /></div>
        <div className="sm:col-span-2"><span className={label}>{tx("Einleitung (Deutsch)")}</span><AdminTextarea rows={3} maxLength={1000} value={f.intro_de} onChange={(e) => set("intro_de", e.target.value)} aria-label={tx("Einleitung Deutsch")} /></div>
        <div className="sm:col-span-2"><span className={label}>{tx("Einleitung (Usbekisch)")}</span><AdminTextarea rows={3} maxLength={1000} value={f.intro_uz} onChange={(e) => set("intro_uz", e.target.value)} aria-label={tx("Einleitung Usbekisch")} /></div>
        <div className="sm:col-span-2">
          <span className={label}>{tx("Schaltet frei nach Stadt")}</span>
          <AdminSelect value={f.unlock_after} onChange={(e) => set("unlock_after", e.target.value)} aria-label={tx("Freischaltung nach")}>
            <option value="">{tx("– sofort offen –")}</option>
            {rooms.filter((r) => r.number !== room.number).map((r) => <option key={r.id} value={r.number}>{r.number}. {r.city}</option>)}
          </AdminSelect>
        </div>
        <div className="sm:col-span-2">
          <span className={label}>{tx("Hintergrundmusik dieser Stadt")}</span>
          <AdminSelect value={f.music_track_id} onChange={(e) => set("music_track_id", e.target.value)} aria-label={tx("Musik")} data-testid="cw-f-music">
            <option value="">{tx("– Standard / Playlist –")}</option>
            {tracks.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
          </AdminSelect>
        </div>
        <div className="sm:col-span-4">
          <span className={label}>{tx("Hintergrundbild")}</span>
          <div className="grid gap-2 sm:grid-cols-[1fr_auto]">
            <AdminSelect value={isUpload ? "__upload" : f.background_key} onChange={(e) => e.target.value !== "__upload" && set("background_key", e.target.value)} aria-label={tx("Hintergrund")} data-testid="cw-f-bg">
              <option value="">{tx("– keines –")}</option>
              {scenes.map((s) => <option key={s} value={`builtin:${s}`}>{tx("Vorlage: {0}", SCENE_NAMES[s] ?? s)}</option>)}
              {isUpload && <option value="__upload">{tx("Eigenes Bild (hochgeladen)")}</option>}
            </AdminSelect>
            <AdminButton variant="secondary" disabled={busy} onClick={onPickFile} data-testid="cw-bg-upload"><Upload size={15} />{" "}{tx("Bild hochladen")}</AdminButton>
          </div>
          <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{tx("PNG, JPEG oder WEBP. Das Bild wird geprüft, verkleinert und als WebP gespeichert.")}</p>
          {room.background && (
            // eslint-disable-next-line @next/next/no-img-element -- admin preview of an own asset
            <img src={room.background} alt={tx("Hintergrund-Vorschau")} loading="lazy" className="mt-2 aspect-video w-full max-w-sm rounded-lg object-cover ring-1 ring-[var(--admin-border)]" data-testid="cw-bg-preview" />
          )}
        </div>
        <label className="flex items-center gap-2 text-sm text-[var(--admin-text-primary)] sm:col-span-4">
          <AdminCheckbox checked={f.is_enabled} aria-label={tx("Stadt aktiv")} onCheckedChange={(c) => set("is_enabled", c)} />{" "}{tx("Stadt aktiv (aus: für Lernende unsichtbar, auch wenn veröffentlicht)")}
        </label>
      </div>
      <AdminButton disabled={busy || !f.city.trim() || !f.title.trim()} data-testid="cw-room-save"
                   onClick={() => onSave({
                     number: Number(f.number) || room.number, city: f.city.trim(), title: f.title.trim(), theme: f.theme.trim() || null, intro_de: f.intro_de.trim() || null, intro_uz: f.intro_uz.trim() || null,
                     unlock_after: f.unlock_after === "" ? null : Number(f.unlock_after), background_key: f.background_key || null, music_track_id: f.music_track_id || null, is_enabled: f.is_enabled,
                   })}>{tx("Speichern")}</AdminButton>
    </AdminCard>
  );
}

function GridPreview({ grid }: { grid: AdminGrid }) {
  const letters = new Map(grid.cells.map((c) => [`${c.row},${c.col}`, c.letter]));
  const numbers = new Map<string, number>();
  grid.entries.forEach((e) => numbers.set(`${e.row},${e.col}`, e.number));
  return (
    <div className="space-y-2" data-testid="cw-grid-preview">
      <p className="text-xs text-[var(--admin-text-muted)]">{tx("{0}×{1} · {2} Wörter · {3}", grid.rows, grid.cols, grid.entries.length, grid.components > 1 ? tx("{0} getrennte Gruppen", grid.components) : tx("ein zusammenhängendes Gitter"))}</p>
      <div className="grid w-fit gap-0.5" style={{ gridTemplateColumns: `repeat(${grid.cols}, 2rem)` }}>
        {Array.from({ length: grid.rows * grid.cols }, (_, i) => {
          const key = `${Math.floor(i / grid.cols)},${i % grid.cols}`;
          const letter = letters.get(key);
          return letter ? (
            <span key={key} className="relative grid h-8 w-8 place-items-center rounded bg-[var(--admin-hover)] text-sm font-bold text-[var(--admin-text-primary)] ring-1 ring-[var(--admin-border-strong)]">
              {numbers.has(key) && <span className="absolute left-0.5 top-0 text-[8px] font-semibold text-[var(--admin-text-muted)]">{numbers.get(key)}</span>}{letter}
            </span>
          ) : <span key={key} className="h-8 w-8" />;
        })}
      </div>
    </div>
  );
}

function Words({ room, words, onChange, onError }: { room: AdminRoom; words: AdminWord[]; onChange: (d: unknown, text: string) => void; onError: (e: unknown) => void }) {
  const [adding, setAdding] = useState(false);
  return (
    <AdminCard className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Wortschatz ({0} aktiv von {1})", room.words_active, words.length)}</h3>
        <AdminButton size="sm" variant="secondary" onClick={() => setAdding((v) => !v)} data-testid="cw-add-word"><Plus size={14} />{" "}{tx("Wort hinzufügen")}</AdminButton>
      </div>
      {adding && <WordForm room={room} onDone={(d) => { setAdding(false); onChange(d, tx("Wort hinzugefügt.")); }} onError={onError} />}
      <ul className="space-y-2" data-testid="cw-words">
        {words.map((w) => <WordRow key={w.id} word={w} onChange={onChange} onError={onError} />)}
      </ul>
    </AdminCard>
  );
}

function WordRow({ word, onChange, onError }: { word: AdminWord; onChange: (d: unknown, text: string) => void; onError: (e: unknown) => void }) {
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const audio = useRef<HTMLInputElement>(null);
  const toggle = useMutation({ mutationFn: (active: boolean) => patchWord(word.id, { is_active: active }), onSuccess: (d) => onChange(d, tx("Gespeichert.")), onError });
  const remove = useMutation({ mutationFn: () => deleteWord(word.id), onSuccess: (d) => onChange(d, tx("Wort gelöscht.")), onError: (e) => { setConfirm(false); onError(e); } });
  const up = useMutation({ mutationFn: (f: File) => uploadWordAudio(word.id, f), onSuccess: (d) => onChange(d, tx("Aussprache hochgeladen.")), onError });
  const unaudio = useMutation({ mutationFn: () => deleteWordAudio(word.id), onSuccess: (d) => onChange(d, tx("Aussprache entfernt.")), onError });
  return (
    <li className={cn("rounded-xl p-3 ring-1 ring-[var(--admin-border)]", !word.is_active && "opacity-60")} data-testid="cw-word" data-answer={word.answer}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="w-6 text-xs font-bold text-[var(--admin-text-muted)]">{word.position}</span>
        <button type="button" className="min-w-0 flex-1 text-left" onClick={() => setOpen((v) => !v)} data-testid="cw-word-open">
          <span className="font-semibold text-[var(--admin-text-primary)]">{word.german}</span> <span className="text-[var(--admin-text-muted)]">→ {word.answer} · {word.uz}</span>
          <span className="block truncate text-xs text-[var(--admin-text-secondary)]">{word.clue_type === "gap" ? word.gap_sentence : word.clue}</span>
        </button>
        {word.audio && <audio controls preload="none" src={word.audio} className="h-8 w-40" />}
        <label className="flex items-center gap-1.5 text-xs text-[var(--admin-text-secondary)]"><AdminCheckbox checked={word.is_active} aria-label={tx("{0} aktiv", word.german)} disabled={toggle.isPending} onCheckedChange={(c) => toggle.mutate(c)} />{" "}{tx("aktiv")}</label>
      </div>
      {open && (
        <div className="mt-3 space-y-3">
          <WordForm word={word} onDone={(d) => { setOpen(false); onChange(d, tx("Gespeichert.")); }} onError={onError} />
          <div className="flex flex-wrap gap-2">
            <AdminButton size="sm" variant="secondary" disabled={up.isPending} onClick={() => audio.current?.click()}><Volume2 size={14} /> {word.audio ? tx("Aussprache ersetzen") : tx("Aussprache hochladen")}</AdminButton>
            <input ref={audio} type="file" accept=".mp3,.m4a,.ogg,.wav" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) up.mutate(f); e.target.value = ""; }} />
            {word.audio && <AdminButton size="sm" variant="ghost" disabled={unaudio.isPending} onClick={() => unaudio.mutate()}>{tx("Aussprache entfernen")}</AdminButton>}
            {!confirm ? <AdminButton size="sm" variant="ghost" onClick={() => setConfirm(true)} data-testid="cw-word-delete"><Trash2 size={14} />{" "}{tx("Löschen")}</AdminButton> : (
              <span className="flex items-center gap-2 text-sm text-[var(--admin-danger)]">{tx("Wort wirklich löschen?")}
                <AdminButton size="sm" variant="danger" disabled={remove.isPending} onClick={() => remove.mutate()} data-testid="cw-word-delete-confirm">{tx("Ja")}</AdminButton>
                <AdminButton size="sm" variant="ghost" onClick={() => setConfirm(false)}>{tx("Nein")}</AdminButton></span>
            )}
          </div>
        </div>
      )}
    </li>
  );
}

function WordForm({ room, word, onDone, onError }: { room?: AdminRoom; word?: AdminWord; onDone: (d: AdminRoomDetail) => void; onError: (e: unknown) => void }) {
  const [f, setF] = useState({
    german: word?.german ?? "", uz: word?.uz ?? "", kind: word?.kind ?? "noun", clue_type: word?.clue_type ?? "definition", clue: word?.clue ?? "", gap_sentence: word?.gap_sentence ?? "",
    example_de: word?.example_de ?? "", example_uz: word?.example_uz ?? "", hint: word?.hint ?? "",
  });
  const set = (k: keyof typeof f, v: string) => setF((p) => ({ ...p, [k]: v }));
  const body = (): WordInput => ({
    german: f.german.trim(), uz: f.uz.trim(), kind: f.kind as AdminWord["kind"], clue_type: f.clue_type as AdminWord["clue_type"], clue: f.clue.trim() || null, gap_sentence: f.gap_sentence.trim() || null,
    example_de: f.example_de.trim() || null, example_uz: f.example_uz.trim() || null, hint: f.hint.trim() || null,
  });
  const save = useMutation({ mutationFn: () => (word ? patchWord(word.id, body()) : addWord(room!.id, body())), onSuccess: onDone, onError });
  return (
    <div className="grid gap-2 sm:grid-cols-2" data-testid="cw-word-form">
      <div><span className={label}>{tx("Deutsches Wort (Schreibweise mit ä ö ü ß)")}</span><AdminInput maxLength={40} value={f.german} onChange={(e) => set("german", e.target.value)} aria-label={tx("Deutsches Wort")} data-testid="cw-wf-german" /></div>
      <div><span className={label}>{tx("Usbekisch")}</span><AdminInput maxLength={120} value={f.uz} onChange={(e) => set("uz", e.target.value)} aria-label={tx("Usbekisch")} data-testid="cw-wf-uz" /></div>
      <div><span className={label}>{tx("Wortart")}</span><AdminSelect value={f.kind} onChange={(e) => set("kind", e.target.value)} aria-label={tx("Wortart")}>{KINDS.map((k) => <option key={k} value={k}>{k}</option>)}</AdminSelect></div>
      <div><span className={label}>{tx("Hinweis-Art")}</span>
        <AdminSelect value={f.clue_type} onChange={(e) => set("clue_type", e.target.value)} aria-label={tx("Hinweis-Art")} data-testid="cw-wf-type">
          <option value="definition">{tx("Definition / Beschreibung")}</option><option value="gap">{tx("Lückensatz (___)")}</option>
        </AdminSelect></div>
      <div className="sm:col-span-2"><span className={label}>{f.clue_type === "gap" ? tx("Lückensatz mit ___") : tx("Definition (Usbekisch oder einfaches Deutsch)")}</span>
        {f.clue_type === "gap"
          ? <AdminInput maxLength={300} value={f.gap_sentence} onChange={(e) => set("gap_sentence", e.target.value)} aria-label={tx("Lückensatz")} data-testid="cw-wf-gap" />
          : <AdminInput maxLength={300} value={f.clue} onChange={(e) => set("clue", e.target.value)} aria-label={tx("Definition")} data-testid="cw-wf-clue" />}
      </div>
      <div><span className={label}>{tx("Beispielsatz (Deutsch)")}</span><AdminInput maxLength={300} value={f.example_de} onChange={(e) => set("example_de", e.target.value)} aria-label={tx("Beispielsatz")} data-testid="cw-wf-ex" /></div>
      <div><span className={label}>{tx("Beispielsatz (Usbekisch)")}</span><AdminInput maxLength={300} value={f.example_uz} onChange={(e) => set("example_uz", e.target.value)} aria-label={tx("Beispielsatz Usbekisch")} /></div>
      <div className="sm:col-span-2"><span className={label}>{tx("Kleiner Tipp (verrät die Lösung nicht)")}</span><AdminInput maxLength={200} value={f.hint} onChange={(e) => set("hint", e.target.value)} aria-label={tx("Tipp")} /></div>
      <div className="sm:col-span-2">
        <AdminButton size="sm" disabled={save.isPending || f.german.trim().length < 2 || !f.uz.trim()} onClick={() => save.mutate()} data-testid="cw-wf-save">{word ? tx("Wort speichern") : tx("Wort anlegen")}</AdminButton>
      </div>
    </div>
  );
}
