"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminInput, AdminLabel, AdminSelect, AdminTextarea } from "@/components/admin/admin-ui";
import {
  deleteTurn,
  dialogAdminError,
  getTopic,
  saveTurn,
  setTopicStatus,
  updateTopic,
  type AdminTopicDetail,
  type AdminTurn,
  type TurnInput,
} from "@/features/admin/services/dialog-admin-service";

const muted = "text-xs text-[var(--admin-text-muted)]";

const KIND_LABEL: Record<string, string> = { say: "Bot spricht", repeat: "Lernende wiederholen", answer: "Lernende antworten" };

function blankTurn(next: number): TurnInput {
  return { position: next, speaker: "bot", kind: "say", text_de: "", text_uz: "", intent: null, slot: null, accepted: [], hint_de: "", hint_uz: "", next_position: null };
}

function toInput(t: AdminTurn): TurnInput {
  return { position: t.position, speaker: t.speaker, kind: t.kind, text_de: t.text_de, text_uz: t.text_uz, intent: t.intent, slot: t.slot, accepted: t.accepted, hint_de: t.hint_de ?? "", hint_uz: t.hint_uz ?? "", next_position: t.next_position };
}

/** One turn: speaker / kind, German + Uzbek text, accepted answers (templates with {slot}), hints. Saving validates on the server (422 text is shown). */
function TurnForm({ topicId, turn, initial, onDone }: { topicId: string; turn?: AdminTurn; initial: TurnInput; onDone: () => void }) {
  const qc = useQueryClient();
  const [form, setForm] = useState<TurnInput>(initial);
  const [accepted, setAccepted] = useState((initial.accepted ?? []).join("\n"));
  const [err, setErr] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () => {
      const speaker = form.kind === "say" ? "bot" : "student";
      return saveTurn(topicId, { ...form, speaker, accepted: form.kind === "answer" ? accepted.split("\n").map((s) => s.trim()).filter(Boolean) : null, intent: form.kind === "answer" ? form.intent : null, next_position: form.next_position || null }, turn?.id);
    },
    onSuccess: (data) => {
      qc.setQueryData(["admin-dialog", "topic", topicId], data);
      void qc.invalidateQueries({ queryKey: ["admin-dialog", "topics"] });
      onDone();
    },
    onError: (e) => setErr(dialogAdminError(e, "Speichern fehlgeschlagen.")),
  });
  const set = <K extends keyof TurnInput>(key: K, value: TurnInput[K]) => setForm((f) => ({ ...f, [key]: value }));

  return (
    <div className="space-y-3 rounded-xl bg-[var(--admin-hover)] p-4" data-testid="dialog-turn-form">
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <AdminLabel htmlFor="dt-pos">Position</AdminLabel>
          <AdminInput id="dt-pos" type="number" min={1} max={200} value={form.position} onChange={(e) => set("position", Number(e.target.value))} />
        </div>
        <div>
          <AdminLabel htmlFor="dt-kind">Art</AdminLabel>
          <AdminSelect id="dt-kind" value={form.kind} onChange={(e) => set("kind", e.target.value as TurnInput["kind"])}>
            {Object.entries(KIND_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </AdminSelect>
        </div>
        <div>
          <AdminLabel htmlFor="dt-next">Nächste Position (optional)</AdminLabel>
          <AdminInput id="dt-next" type="number" min={1} value={form.next_position ?? ""} onChange={(e) => set("next_position", e.target.value ? Number(e.target.value) : null)} />
        </div>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <AdminLabel htmlFor="dt-de">{form.kind === "answer" ? "Beispielantwort (Deutsch)" : "Text (Deutsch)"}</AdminLabel>
          <AdminTextarea id="dt-de" rows={2} value={form.text_de} onChange={(e) => set("text_de", e.target.value)} />
        </div>
        <div>
          <AdminLabel htmlFor="dt-uz">{form.kind === "answer" ? "Anweisung / Übersetzung (Usbekisch, lateinisch)" : "Übersetzung (Usbekisch, lateinisch)"}</AdminLabel>
          <AdminTextarea id="dt-uz" rows={2} value={form.text_uz} onChange={(e) => set("text_uz", e.target.value)} />
        </div>
      </div>
      {form.kind === "answer" && (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <AdminLabel htmlFor="dt-intent">Absicht (INTENT)</AdminLabel>
              <AdminInput id="dt-intent" value={form.intent ?? ""} onChange={(e) => set("intent", e.target.value)} placeholder="z. B. NAME" />
            </div>
            <div>
              <AdminLabel htmlFor="dt-slot">Merk-Feld (slot)</AdminLabel>
              <AdminInput id="dt-slot" value={form.slot ?? ""} onChange={(e) => set("slot", e.target.value)} placeholder="z. B. name" />
            </div>
          </div>
          <div>
            <AdminLabel htmlFor="dt-acc">Akzeptierte Antworten (eine pro Zeile; {"{slot}"} = freies Wort, {"{*}"} = beliebiger Text)</AdminLabel>
            <AdminTextarea id="dt-acc" rows={4} value={accepted} onChange={(e) => setAccepted(e.target.value)} />
          </div>
        </>
      )}
      {form.kind !== "say" && (
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <AdminLabel htmlFor="dt-hde">Hinweis (Deutsch){form.kind === "answer" ? " – Pflicht" : ""}</AdminLabel>
            <AdminInput id="dt-hde" value={form.hint_de ?? ""} onChange={(e) => set("hint_de", e.target.value)} />
          </div>
          <div>
            <AdminLabel htmlFor="dt-huz">Hinweis (Usbekisch)</AdminLabel>
            <AdminInput id="dt-huz" value={form.hint_uz ?? ""} onChange={(e) => set("hint_uz", e.target.value)} />
          </div>
        </div>
      )}
      {err && <p className="text-sm text-[var(--admin-danger)]" role="alert" data-testid="dialog-turn-error">{err}</p>}
      <div className="flex gap-2">
        <AdminButton size="sm" onClick={() => { setErr(null); save.mutate(); }} disabled={save.isPending} data-testid="dialog-turn-save">Speichern</AdminButton>
        <AdminButton size="sm" variant="ghost" onClick={onDone}>Abbrechen</AdminButton>
      </div>
    </div>
  );
}

/** Topic detail: metadata, readiness problems, publish / unpublish and the turn script. */
export default function TopicEditor({ topicId, scenes, levels, onClose }: { topicId: string; scenes: string[]; levels: string[]; onClose: () => void }) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["admin-dialog", "topic", topicId], queryFn: () => getTopic(topicId) });
  const [editing, setEditing] = useState<string | "new" | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const topic = q.data;

  const refresh = (data: AdminTopicDetail) => {
    qc.setQueryData(["admin-dialog", "topic", topicId], data);
    void qc.invalidateQueries({ queryKey: ["admin-dialog", "topics"] });
  };
  const status = useMutation({
    mutationFn: (next: "draft" | "published") => setTopicStatus(topicId, next),
    onSuccess: (d) => { setErr(null); refresh(d); },
    onError: (e) => setErr(dialogAdminError(e, "Status konnte nicht geändert werden.")),
  });
  const remove = useMutation({
    mutationFn: (turnId: string) => deleteTurn(topicId, turnId),
    onSuccess: (d) => { setErr(null); refresh(d); },
    onError: (e) => setErr(dialogAdminError(e, "Löschen fehlgeschlagen.")),
  });
  const meta = useMutation({
    mutationFn: (body: Parameters<typeof updateTopic>[1]) => updateTopic(topicId, body),
    onSuccess: (d) => { setErr(null); refresh(d); },
    onError: (e) => setErr(dialogAdminError(e, "Speichern fehlgeschlagen.")),
  });

  if (q.isLoading) return <AdminCard><p className="text-sm text-[var(--admin-text-secondary)]">Lädt…</p></AdminCard>;
  if (!topic) return <AdminCard><p className="text-sm text-[var(--admin-danger)]">Thema konnte nicht geladen werden.</p></AdminCard>;
  const nextPos = (topic.turn_list.at(-1)?.position ?? 0) + 1;

  return (
    <div className="space-y-4" data-testid="dialog-topic-editor">
      <AdminCard>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-[var(--admin-text-primary)]">{topic.title_de} <span className={muted}>({topic.slug} · {topic.level})</span></h2>
            <p className={muted}>{topic.turns} Züge, davon {topic.student_turns} Antworten · {topic.status === "published" ? "veröffentlicht" : "Entwurf"}</p>
          </div>
          <div className="flex gap-2">
            {topic.status === "published" ? (
              <AdminButton size="sm" variant="secondary" onClick={() => status.mutate("draft")} disabled={status.isPending} data-testid="dialog-unpublish">Zurückziehen</AdminButton>
            ) : (
              <AdminButton size="sm" onClick={() => status.mutate("published")} disabled={status.isPending} data-testid="dialog-publish">Veröffentlichen</AdminButton>
            )}
            <AdminButton size="sm" variant="ghost" onClick={onClose}>Schließen</AdminButton>
          </div>
        </div>
        {topic.problems.length > 0 && <p className="mt-2 text-sm text-[var(--admin-danger)]" data-testid="dialog-problems">Nicht veröffentlichungsbereit: {topic.problems.join(", ")}</p>}
        {err && <p className="mt-2 text-sm text-[var(--admin-danger)]" role="alert" data-testid="dialog-editor-error">{err}</p>}

        <form className="mt-4 grid gap-3 sm:grid-cols-2" onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          meta.mutate({
            title_de: String(f.get("title_de")), title_uz: String(f.get("title_uz")), description_de: String(f.get("description_de") ?? ""), description_uz: String(f.get("description_uz") ?? ""),
            scene_key: String(f.get("scene_key")), level: String(f.get("level")), estimated_minutes: Number(f.get("estimated_minutes")), sort_order: Number(f.get("sort_order")),
          });
        }}>
          <div><AdminLabel htmlFor="tm-tde">Titel (Deutsch)</AdminLabel><AdminInput id="tm-tde" name="title_de" defaultValue={topic.title_de} required /></div>
          <div><AdminLabel htmlFor="tm-tuz">Titel (Usbekisch)</AdminLabel><AdminInput id="tm-tuz" name="title_uz" defaultValue={topic.title_uz} required /></div>
          <div><AdminLabel htmlFor="tm-dde">Beschreibung (Deutsch)</AdminLabel><AdminInput id="tm-dde" name="description_de" defaultValue={topic.description_de ?? ""} /></div>
          <div><AdminLabel htmlFor="tm-duz">Beschreibung (Usbekisch)</AdminLabel><AdminInput id="tm-duz" name="description_uz" defaultValue={topic.description_uz ?? ""} /></div>
          <div><AdminLabel htmlFor="tm-scene">Szene</AdminLabel><AdminSelect id="tm-scene" name="scene_key" defaultValue={topic.scene_key}>{scenes.map((s) => <option key={s}>{s}</option>)}</AdminSelect></div>
          <div><AdminLabel htmlFor="tm-level">Niveau</AdminLabel><AdminSelect id="tm-level" name="level" defaultValue={topic.level}>{levels.map((s) => <option key={s}>{s}</option>)}</AdminSelect></div>
          <div><AdminLabel htmlFor="tm-min">Dauer (Min.)</AdminLabel><AdminInput id="tm-min" name="estimated_minutes" type="number" min={1} max={60} defaultValue={topic.estimated_minutes} /></div>
          <div><AdminLabel htmlFor="tm-sort">Reihenfolge</AdminLabel><AdminInput id="tm-sort" name="sort_order" type="number" min={0} max={999} defaultValue={topic.sort_order} /></div>
          <div className="sm:col-span-2"><AdminButton size="sm" type="submit" disabled={meta.isPending} data-testid="dialog-meta-save">Thema speichern</AdminButton></div>
        </form>
      </AdminCard>

      <AdminCard>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-base font-semibold text-[var(--admin-text-primary)]">Gesprächsablauf</h3>
          <AdminButton size="sm" variant="secondary" onClick={() => setEditing("new")} data-testid="dialog-turn-add">Zug hinzufügen</AdminButton>
        </div>
        {editing === "new" && <div className="mb-3"><TurnForm key="new" topicId={topicId} initial={blankTurn(nextPos)} onDone={() => setEditing(null)} /></div>}
        <ol className="space-y-2" data-testid="dialog-turn-list">
          {topic.turn_list.map((t) => (
            <li key={t.id} className="rounded-xl ring-1 ring-[var(--admin-border)]" data-position={t.position}>
              {editing === t.id ? (
                <TurnForm key={t.id} topicId={topicId} turn={t} initial={toInput(t)} onDone={() => setEditing(null)} />
              ) : (
                <div className="flex flex-wrap items-start justify-between gap-2 p-3">
                  <div className="min-w-0 flex-1 text-sm text-[var(--admin-text-primary)]">
                    <p><span className="mr-2 font-mono text-xs text-[var(--admin-text-muted)]">{t.position}</span><span className="mr-2 rounded bg-[var(--admin-hover)] px-1.5 py-0.5 text-[11px] font-semibold">{KIND_LABEL[t.kind]}</span>{t.text_de}</p>
                    <p className={muted}>{t.text_uz}{t.accepted.length ? ` · ${t.accepted.length} Varianten` : ""}{t.slot ? ` · slot: ${t.slot}` : ""}{t.next_position ? ` · → ${t.next_position}` : ""}</p>
                  </div>
                  <div className="flex gap-1">
                    <AdminButton size="sm" variant="ghost" onClick={() => setEditing(t.id)}>Bearbeiten</AdminButton>
                    <AdminButton size="sm" variant="ghost" onClick={() => { if (window.confirm(`Zug ${t.position} löschen?`)) remove.mutate(t.id); }}>Löschen</AdminButton>
                  </div>
                </div>
              )}
            </li>
          ))}
        </ol>
      </AdminCard>
    </div>
  );
}
