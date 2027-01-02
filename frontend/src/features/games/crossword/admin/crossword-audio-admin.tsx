"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Music, Pencil, Replace, Star, Trash2, Upload } from "lucide-react";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput } from "@/components/admin/admin-ui";
import {
  assignTrackToAll, cwErrorMessage, deleteTrack, listTracks, patchTrack, replaceTrackFile, uploadTrack, type AdminSetting, type AdminTrack,
} from "@/features/admin/services/crossword-admin-service";
import SettingsForm from "@/features/games/crossword/admin/crossword-settings-form";
import { tx } from "@/lib/i18n/tx";

const muted = "text-sm text-[var(--admin-text-secondary)]";
const EXTS = [".mp3", ".ogg", ".wav", ".m4a"];
const mb = (bytes: number) => `${(bytes / 1048576).toFixed(2)} MB`;

/** Audio Management: background music for the map and the rooms (upload, preview, activate, default, per-room / all-rooms, replace, delete) + playback settings. */
export default function AudioAdmin({ settings }: { settings: AdminSetting[] }) {
  const qc = useQueryClient();
  const tracks = useQuery({ queryKey: ["admin-crossword", "tracks"], queryFn: listTracks });
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const maxMb = tracks.data?.max_mb ?? 8;

  const refresh = () => {
    void qc.invalidateQueries({ queryKey: ["admin-crossword"] });
    void qc.invalidateQueries({ queryKey: ["crossword-home"] });
  };
  const fail = (e: unknown) => setMsg({ ok: false, text: cwErrorMessage(e, tx("Aktion fehlgeschlagen.")) });
  const ok = (text: string) => { setMsg({ ok: true, text }); refresh(); };

  function precheck(f: File): string | null {
    const name = f.name.toLowerCase();
    if (!EXTS.some((e) => name.endsWith(e))) return tx("Erlaubt sind nur MP3, M4A, OGG und WAV.");
    if (f.size === 0) return tx("Die Datei ist leer.");
    if (f.size > maxMb * 1048576) return tx("Die Datei ist größer als {0} MB.", maxMb);
    return null;
  }

  const upload = useMutation({
    mutationFn: () => uploadTrack(file!, title.trim(), description.trim() || undefined),
    onSuccess: () => { setTitle(""); setDescription(""); setFile(null); if (picker.current) picker.current.value = ""; ok(tx("Titel hochgeladen.")); },
    onError: fail,
  });
  const patch = useMutation({ mutationFn: (v: { id: string; data: Parameters<typeof patchTrack>[1] }) => patchTrack(v.id, v.data), onSuccess: () => ok(tx("Gespeichert.")), onError: fail });
  const remove = useMutation({ mutationFn: (id: string) => deleteTrack(id), onSuccess: () => ok(tx("Titel gelöscht.")), onError: fail });
  const assign = useMutation({ mutationFn: (id: string | null) => assignTrackToAll(id), onSuccess: () => ok(tx("Zuordnung für alle Städte gespeichert.")), onError: fail });
  const replace = useMutation({ mutationFn: (v: { id: string; file: File }) => replaceTrackFile(v.id, v.file), onSuccess: () => ok(tx("Datei ersetzt.")), onError: fail });

  const items = tracks.data?.items ?? [];
  return (
    <div className="space-y-5" data-testid="admin-crossword-audio">
      <AdminCard>
        <h2 className="mb-1 text-base font-semibold text-[var(--admin-text-primary)]">{tx("Hintergrundmusik hochladen")}</h2>
        <p className={`${muted} mb-3`}>{tx("Formate: MP3, M4A, OGG, WAV · höchstens {0} MB. Die Datei wird anhand ihres Inhalts geprüft, nicht nur anhand der Endung.", maxMb)}</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <AdminInput placeholder={tx("Titel")} maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} data-testid="cw-track-title" />
          <AdminInput placeholder={tx("Beschreibung (optional)")} maxLength={300} value={description} onChange={(e) => setDescription(e.target.value)} />
          <input ref={picker} type="file" accept=".mp3,.m4a,.ogg,.wav,audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/wav,audio/x-wav" data-testid="cw-track-file"
                 className="block w-full text-sm text-[var(--admin-text-secondary)] file:mr-3 file:rounded-lg file:border-0 file:bg-[var(--admin-hover)] file:px-3 file:py-2 file:text-sm file:font-semibold"
                 onChange={(e) => {
                   const f = e.target.files?.[0] ?? null;
                   const problem = f ? precheck(f) : null;
                   if (problem) { setMsg({ ok: false, text: problem }); setFile(null); e.target.value = ""; return; }
                   setMsg(null);
                   setFile(f);
                   if (f && !title.trim()) setTitle(f.name.replace(/\.[^.]+$/, "").slice(0, 120));
                 }} />
          <div>
            <AdminButton onClick={() => upload.mutate()} disabled={!file || !title.trim() || upload.isPending} data-testid="cw-track-upload"><Upload size={16} />{" "}{tx("Hochladen")}</AdminButton>
          </div>
        </div>
        {msg && <p className={`mt-3 text-sm ${msg.ok ? "text-emerald-500" : "text-[var(--admin-danger)]"}`} role="status" data-testid="cw-audio-msg">{msg.text}</p>}
      </AdminCard>

      <AdminCard>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Titel ({0})", items.length)}</h2>
          <AdminButton variant="secondary" size="sm" disabled={assign.isPending} onClick={() => assign.mutate(null)} data-testid="cw-assign-none">{tx("Zuordnung aller Städte entfernen")}</AdminButton>
        </div>
        {tracks.isLoading && <p className={muted}>{tx("Lädt…")}</p>}
        {!tracks.isLoading && items.length === 0 && <p className={muted} data-testid="cw-tracks-empty">{tx("Noch keine Musik hochgeladen – das Spiel läuft dann ohne Hintergrundmusik.")}</p>}
        <ul className="space-y-3" data-testid="cw-tracks">
          {items.map((t) => (
            <TrackRow key={t.id} track={t} busy={patch.isPending || remove.isPending || assign.isPending || replace.isPending}
                      onPatch={(data) => patch.mutate({ id: t.id, data })} onDelete={() => remove.mutate(t.id)} onAssign={() => assign.mutate(t.id)}
                      onReplace={(f) => { const p = precheck(f); if (p) setMsg({ ok: false, text: p }); else replace.mutate({ id: t.id, file: f }); }} />
          ))}
        </ul>
      </AdminCard>

      <div>
        <h2 className="mb-2 text-base font-semibold text-[var(--admin-text-primary)]">{tx("Wiedergabe & Lautstärke")}</h2>
        <SettingsForm settings={settings} keys={["music_volume", "sfx_volume", "music_loop", "music_mode", "music_continue", "max_audio_mb"]} testid="cw-audio-settings" />
      </div>
    </div>
  );
}

function TrackRow({ track, busy, onPatch, onDelete, onAssign, onReplace }: {
  track: AdminTrack; busy: boolean; onPatch: (d: Parameters<typeof patchTrack>[1]) => void; onDelete: () => void; onAssign: () => void; onReplace: (f: File) => void;
}) {
  const [edit, setEdit] = useState(false);
  const [name, setName] = useState(track.title);
  const [note, setNote] = useState(track.description ?? "");
  const [order, setOrder] = useState(String(track.sort_order));
  const [confirm, setConfirm] = useState(false);
  const replacer = useRef<HTMLInputElement>(null);
  return (
    <li className="rounded-xl p-3 ring-1 ring-[var(--admin-border)]" data-testid="cw-track" data-active={track.is_active ? "1" : "0"}>
      <div className="flex flex-wrap items-center gap-3">
        <Music size={18} className="text-[var(--admin-primary)]" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <p className="truncate font-semibold text-[var(--admin-text-primary)]">{track.title}{track.is_default && <span className="ml-2 rounded bg-[var(--admin-primary)]/15 px-1.5 py-0.5 text-xs text-[var(--admin-primary)]">{tx("Standard")}</span>}</p>
          <p className="text-xs text-[var(--admin-text-muted)]">{tx("{0} · {1} · in {2} Stadt/Städten · Reihenfolge {3}", track.ext.toUpperCase(), mb(track.size_bytes), track.rooms_using, track.sort_order)}</p>
          {track.description && <p className="text-xs text-[var(--admin-text-secondary)]">{track.description}</p>}
        </div>
        <label className="flex items-center gap-2 text-sm text-[var(--admin-text-secondary)]">
          <AdminCheckbox checked={track.is_active} aria-label={tx("{0} aktiv", track.title)} disabled={busy} onCheckedChange={(c) => onPatch({ is_active: c })} />{" "}{tx("aktiv")}
        </label>
      </div>
      <audio controls preload="none" src={track.url} className="mt-2 h-9 w-full" data-testid="cw-track-preview" />
      <div className="mt-2 flex flex-wrap gap-2">
        <AdminButton size="sm" variant="secondary" disabled={busy || track.is_default} onClick={() => onPatch({ is_default: true })}><Star size={14} />{" "}{tx("Als Standard")}</AdminButton>
        <AdminButton size="sm" variant="secondary" disabled={busy} onClick={onAssign} data-testid="cw-assign-all">{tx("Allen Städten zuweisen")}</AdminButton>
        <AdminButton size="sm" variant="secondary" disabled={busy} onClick={() => setEdit((v) => !v)}><Pencil size={14} />{" "}{tx("Bearbeiten")}</AdminButton>
        <AdminButton size="sm" variant="secondary" disabled={busy} onClick={() => replacer.current?.click()}><Replace size={14} />{" "}{tx("Datei ersetzen")}</AdminButton>
        <input ref={replacer} type="file" accept=".mp3,.m4a,.ogg,.wav"className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) onReplace(f); e.target.value = ""; }} />
        {!confirm ? (
          <AdminButton size="sm" variant="ghost" disabled={busy} onClick={() => setConfirm(true)} data-testid="cw-track-delete"><Trash2 size={14} />{" "}{tx("Löschen")}</AdminButton>
        ) : (
          <span className="flex items-center gap-2 text-sm text-[var(--admin-danger)]">
            {tx("Wirklich löschen? Städte mit diesem Titel verlieren ihre Zuordnung.")}
            <AdminButton size="sm" variant="danger" disabled={busy} onClick={onDelete} data-testid="cw-track-delete-confirm">{tx("Ja, löschen")}</AdminButton>
            <AdminButton size="sm" variant="ghost" onClick={() => setConfirm(false)}>{tx("Abbrechen")}</AdminButton>
          </span>
        )}
      </div>
      {edit && (
        <div className="mt-3 grid gap-2 sm:grid-cols-[1fr_1fr_6rem_auto]">
          <AdminInput value={name} maxLength={120} onChange={(e) => setName(e.target.value)} aria-label={tx("Titel")} />
          <AdminInput value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} aria-label={tx("Beschreibung")} />
          <AdminInput type="number" min={0} max={1000} value={order} onChange={(e) => setOrder(e.target.value)} aria-label={tx("Reihenfolge")} />
          <AdminButton size="sm" disabled={busy || !name.trim()} onClick={() => { onPatch({ title: name.trim(), description: note.trim() || null, sort_order: Math.max(0, Math.min(1000, Number(order) || 0)) }); setEdit(false); }}>{tx("Speichern")}</AdminButton>
        </div>
      )}
    </li>
  );
}
