"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminInput, AdminLabel, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import TopicEditor from "@/features/dialog/admin/topic-editor";
import {
  createTopic,
  dialogAdminError,
  getProviders,
  getSettings,
  getStats,
  listTopics,
  saveSettings,
  type AdminSetting,
} from "@/features/admin/services/dialog-admin-service";
import { cn } from "@/lib/utils";

const TABS = [
  { key: "topics", label: "Themen & Skripte" },
  { key: "providers", label: "Anbieter" },
  { key: "settings", label: "Schwellen & Limits" },
  { key: "stats", label: "Statistik" },
] as const;
type Tab = (typeof TABS)[number]["key"];

const muted = "text-sm text-[var(--admin-text-secondary)]";

const SETTING_LABEL: Record<string, string> = {
  tts_provider: "Text-to-Speech (Anbieter)",
  stt_provider: "Spracherkennung (Anbieter)",
  pron_provider: "Aussprache-Bewertung (Anbieter)",
  tts_voice: "Stimme",
  tts_speed: "Sprechtempo",
  accept_accuracy: "Mindest-Wortgenauigkeit (%)",
  min_pronunciation: "Mindest-Aussprachewert (%)",
  min_confidence: "Mindest-Erkennungssicherheit (%)",
  max_retries: "Wiederholungen pro Satz",
  allowed_errors: "Tolerierte kleine Fehler pro Satz",
  daily_attempt_limit: "Antworten pro Tag und Lernenden",
};

function NewTopic({ scenes, levels, onCreated }: { scenes: string[]; levels: string[]; onCreated: (id: string) => void }) {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const create = useMutation({
    mutationFn: (f: FormData) => createTopic({
      slug: String(f.get("slug")), level: String(f.get("level")), title_de: String(f.get("title_de")), title_uz: String(f.get("title_uz")),
      scene_key: String(f.get("scene_key")), sort_order: 100, estimated_minutes: 5,
    }),
    onSuccess: (d) => { void qc.invalidateQueries({ queryKey: ["admin-dialog", "topics"] }); setOpen(false); onCreated(d.id); },
    onError: (e) => setErr(dialogAdminError(e, "Anlegen fehlgeschlagen.")),
  });
  if (!open) return <AdminButton size="sm" variant="secondary" onClick={() => setOpen(true)} data-testid="dialog-new-topic">Neues Thema</AdminButton>;
  return (
    <form className="grid gap-3 rounded-xl bg-[var(--admin-hover)] p-4 sm:grid-cols-2" data-testid="dialog-new-form" onSubmit={(e) => { e.preventDefault(); setErr(null); create.mutate(new FormData(e.currentTarget)); }}>
      <div><AdminLabel htmlFor="nt-slug">Kennung (slug)</AdminLabel><AdminInput id="nt-slug" name="slug" required minLength={2} maxLength={40} pattern="[a-z0-9\-]+" placeholder="z. B. im-restaurant" /></div>
      <div><AdminLabel htmlFor="nt-level">Niveau (A1–C1)</AdminLabel><AdminSelect id="nt-level" name="level" defaultValue="A1">{levels.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
      <div><AdminLabel htmlFor="nt-de">Titel (Deutsch)</AdminLabel><AdminInput id="nt-de" name="title_de" required /></div>
      <div><AdminLabel htmlFor="nt-uz">Titel (Usbekisch)</AdminLabel><AdminInput id="nt-uz" name="title_uz" required /></div>
      <div><AdminLabel htmlFor="nt-scene">Szene</AdminLabel><AdminSelect id="nt-scene" name="scene_key">{scenes.map((s) => <option key={s}>{s}</option>)}</AdminSelect></div>
      {err && <p className="text-sm text-[var(--admin-danger)] sm:col-span-2" role="alert">{err}</p>}
      <div className="flex gap-2 sm:col-span-2">
        <AdminButton size="sm" type="submit" disabled={create.isPending}>Anlegen (Entwurf)</AdminButton>
        <AdminButton size="sm" variant="ghost" type="button" onClick={() => setOpen(false)}>Abbrechen</AdminButton>
      </div>
    </form>
  );
}

function SettingsTab() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["admin-dialog", "settings"], queryFn: getSettings });
  const [draft, setDraft] = useState<Record<string, string | number>>({});
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const save = useMutation({
    mutationFn: () => saveSettings(draft),
    onSuccess: (res) => { qc.setQueryData(["admin-dialog", "settings"], res); void qc.invalidateQueries({ queryKey: ["admin-dialog", "providers"] }); setDraft({}); setMsg({ ok: true, text: "Gespeichert." }); },
    onError: (e) => setMsg({ ok: false, text: dialogAdminError(e, "Speichern fehlgeschlagen (nur Super-Admins dürfen Einstellungen ändern).") }),
  });
  const rows: AdminSetting[] = q.data?.settings ?? [];
  const value = (s: AdminSetting) => (s.key in draft ? draft[s.key] : s.value);
  return (
    <AdminCard>
      {q.isLoading && <p className={muted}>Lädt…</p>}
      <div className="grid gap-4 sm:grid-cols-2" data-testid="dialog-settings">
        {rows.map((s) => (
          <div key={s.key}>
            <AdminLabel htmlFor={`ds-${s.key}`}>{SETTING_LABEL[s.key] ?? s.key}</AdminLabel>
            {s.kind === "choice" ? (
              <AdminSelect id={`ds-${s.key}`} value={String(value(s))} onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.value }))} data-testid={`ds-${s.key}`}>
                {(s.choices ?? []).map((c) => <option key={c} value={c}>{c === "" ? "(Standard des Servers)" : c}</option>)}
              </AdminSelect>
            ) : (
              <AdminInput id={`ds-${s.key}`} type="number" min={s.min} max={s.max} value={String(value(s))} onChange={(e) => setDraft((d) => ({ ...d, [s.key]: Number(e.target.value) }))} data-testid={`ds-${s.key}`} />
            )}
            <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{s.description}</p>
          </div>
        ))}
      </div>
      <div className="mt-4 flex items-center gap-3">
        <AdminButton onClick={() => { setMsg(null); save.mutate(); }} disabled={save.isPending || Object.keys(draft).length === 0} data-testid="dialog-settings-save">Speichern</AdminButton>
        {msg && <span className={cn("text-sm", msg.ok ? "text-emerald-500" : "text-[var(--admin-danger)]")} role="status">{msg.text}</span>}
      </div>
      <p className="mt-3 text-xs text-[var(--admin-text-muted)]">Schlüssel (API-Keys) werden nur als Umgebungsvariablen auf dem Server gesetzt und hier nie angezeigt. Änderungen an den Schwellen gelten für neue Antworten sofort; einzelne Sätze können eigene Schwellen haben.</p>
    </AdminCard>
  );
}

function ProvidersTab() {
  const q = useQuery({ queryKey: ["admin-dialog", "providers"], queryFn: getProviders });
  const p = q.data;
  const flag = (ok: boolean) => <span className={ok ? "text-emerald-500" : "text-[var(--admin-danger)]"}>{ok ? "konfiguriert" : "kein Schlüssel"}</span>;
  return (
    <AdminCard>
      {q.isLoading && <p className={muted}>Lädt…</p>}
      {p && (
        <div className="space-y-4 text-sm text-[var(--admin-text-primary)]" data-testid="dialog-providers">
          <section>
            <h3 className="font-semibold">Sprachausgabe (VIZU-Bot)</h3>
            <p className={muted}>Gewählt: <b>{p.tts.selected}</b> · Reihenfolge: {p.tts.chain.join(" → ") || "–"}{p.tts.browser_fallback ? " → Browser-Stimme (Ersatz)" : ""} · Server-Audio: {p.voice.server_audio ? "ja" : "nein (nur Browser-Stimme)"}</p>
            <ul className="mt-1 flex flex-wrap gap-x-4">{Object.entries(p.tts.configured).map(([k, v]) => <li key={k}>{k}: {flag(Boolean(v))}</li>)}</ul>
          </section>
          <section>
            <h3 className="font-semibold">Spracherkennung</h3>
            <p className={muted}>Gewählt: <b>{p.stt.selected}</b></p>
            <ul className="mt-1 flex flex-wrap gap-x-4">{Object.entries(p.stt.configured).map(([k, v]) => <li key={k}>{k}: {flag(Boolean(v))}</li>)}</ul>
          </section>
          <section>
            <h3 className="font-semibold">Aussprache-Bewertung</h3>
            <p className={muted}>Gewählt: <b>{p.pronunciation.selected}</b> · Azure: {flag(p.pronunciation.azure_configured)} · Phonem-Ebene: {p.pronunciation.phoneme_level ? "ja" : "nein – Bewertung durch Textvergleich (Wortgenauigkeit, Vollständigkeit, Reihenfolge)"}</p>
          </section>
          <section>
            <h3 className="font-semibold">KI-Tutor für freie Antworten</h3>
            <p className={muted}>{flag(p.tutor.configured)} – bewertet nur Antworten, die keine Vorlage trifft; er kann keine Züge überspringen oder den Abschluss vergeben.</p>
          </section>
        </div>
      )}
    </AdminCard>
  );
}

function StatsTab() {
  const q = useQuery({ queryKey: ["admin-dialog", "stats"], queryFn: getStats });
  const s = q.data;
  return (
    <div className="space-y-4" data-testid="dialog-stats">
      {q.isLoading && <AdminCard><p className={muted}>Lädt…</p></AdminCard>}
      {s && (
        <>
          <AdminCard>
            <p className={muted}>Anonymisiert: nur Zähler, keine Namen, Aufnahmen oder Texte der Lernenden. Antworten insgesamt: <b>{s.attempts_total}</b></p>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-sm text-[var(--admin-text-primary)]">
                <thead><tr className="text-xs font-semibold text-[var(--admin-text-muted)]"><th className="py-1.5 pr-3">Thema</th><th className="pr-3">Niveau</th><th className="pr-3">Status</th><th className="pr-3">Gestartet</th><th className="pr-3">Abgeschlossen</th><th className="pr-3">Abgebrochen</th><th className="pr-3">Ø Punkte</th><th>Ø Wiederholungen</th></tr></thead>
                <tbody>
                  {s.topics.map((t) => (
                    <tr key={t.slug} className="border-t border-[var(--admin-border)]">
                      <td className="py-1.5 pr-3 font-medium">{t.title_de}</td><td className="pr-3">{t.level}</td><td className="pr-3">{t.status === "published" ? "veröffentlicht" : "Entwurf"}</td>
                      <td className="pr-3">{t.started}</td><td className="pr-3">{t.completed} ({t.students_completed} Lernende)</td><td className="pr-3">{t.abandoned}</td><td className="pr-3">{t.avg_score ?? "–"}</td><td>{t.avg_retries ?? "–"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </AdminCard>
          <div className="grid gap-4 sm:grid-cols-2">
            <AdminCard>
              <h3 className="mb-2 text-sm font-semibold text-[var(--admin-text-primary)]">Schwierigste Züge</h3>
              {s.hardest_turns.length === 0 ? <p className={muted}>Noch zu wenige Daten.</p> : (
                <ul className="space-y-1 text-sm text-[var(--admin-text-primary)]">{s.hardest_turns.map((h) => <li key={`${h.slug}-${h.position}`}>{h.slug} · Zug {h.position}: {h.fail_rate} % Fehler ({h.failed}/{h.attempts})</li>)}</ul>
              )}
            </AdminCard>
            <AdminCard>
              <h3 className="mb-2 text-sm font-semibold text-[var(--admin-text-primary)]">Häufige Ausspracheprobleme</h3>
              {s.common_issues.length === 0 ? <p className={muted}>Noch zu wenige Daten.</p> : (
                <ul className="space-y-1 text-sm text-[var(--admin-text-primary)]">{s.common_issues.map((c) => <li key={c.code}>{c.code}: {c.count}×</li>)}</ul>
              )}
            </AdminCard>
          </div>
        </>
      )}
    </div>
  );
}

/** Admin → VIZU Dialog: topics and scripts (A1–C1, publish / unpublish), providers, thresholds, anonymised statistics. */
export default function DialogAdmin() {
  const [tab, setTab] = useState<Tab>("topics");
  const [selected, setSelected] = useState<string | null>(null);
  const topics = useQuery({ queryKey: ["admin-dialog", "topics"], queryFn: listTopics });
  const data = topics.data;

  return (
    <div data-testid="admin-dialog">
      <AdminPageHeader title="VIZU Dialog" description="KI-Sprechdialoge mit VIZU-Bot: Themen und Skripte (Deutsch + Usbekisch), Anbieter, Schwellenwerte und Statistik. Neue Themen bleiben Entwürfe, bis sie veröffentlicht werden." />
      <div className="mb-5 flex gap-1 overflow-x-auto rounded-xl bg-[var(--admin-card)] p-1 ring-1 ring-[var(--admin-border)]" role="tablist">
        {TABS.map((t) => (
          <button key={t.key} type="button" role="tab" aria-selected={tab === t.key} onClick={() => setTab(t.key)} data-testid={`admin-dialog-tab-${t.key}`}
                  className={cn("shrink-0 rounded-lg px-4 py-2 text-sm font-semibold transition", tab === t.key ? "bg-[var(--admin-primary)] text-white" : "text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)]")}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === "topics" && (
        <div className="space-y-4">
          {topics.isLoading && <AdminCard><p className={muted}>Lädt…</p></AdminCard>}
          {topics.isError && <AdminCard><p className="text-sm text-[var(--admin-danger)]">Konnte nicht geladen werden.</p></AdminCard>}
          {data && !selected && (
            <AdminCard>
              <div className="mb-3 flex items-center justify-between gap-3">
                <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Themen</h2>
                <NewTopic scenes={data.scenes} levels={data.levels} onCreated={setSelected} />
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm text-[var(--admin-text-primary)]" data-testid="admin-dialog-table">
                  <thead><tr className="text-xs font-semibold text-[var(--admin-text-muted)]"><th className="py-1.5 pr-3">Thema</th><th className="pr-3">Niveau</th><th className="pr-3">Szene</th><th className="pr-3">Züge</th><th className="pr-3">Status</th><th /></tr></thead>
                  <tbody>
                    {data.topics.map((t) => (
                      <tr key={t.id} className="border-t border-[var(--admin-border)]" data-slug={t.slug}>
                        <td className="py-1.5 pr-3 font-medium">{t.title_de}<span className="block text-xs font-normal text-[var(--admin-text-muted)]">{t.title_uz}</span></td>
                        <td className="pr-3">{t.level}</td><td className="pr-3">{t.scene_key}</td><td className="pr-3">{t.turns} ({t.student_turns})</td>
                        <td className="pr-3">{t.status === "published" ? "veröffentlicht" : "Entwurf"}</td>
                        <td className="text-right"><AdminButton size="sm" variant="secondary" onClick={() => setSelected(t.id)} data-testid="admin-dialog-open">Bearbeiten</AdminButton></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </AdminCard>
          )}
          {data && selected && <TopicEditor key={selected} topicId={selected} scenes={data.scenes} levels={data.levels} onClose={() => setSelected(null)} />}
        </div>
      )}
      {tab === "providers" && <ProvidersTab />}
      {tab === "settings" && <SettingsTab />}
      {tab === "stats" && <StatsTab />}
    </div>
  );
}
