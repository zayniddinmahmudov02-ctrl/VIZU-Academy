"use client";

import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Captions, Eye, EyeOff, Save, Trash2, Upload } from "lucide-react";

import { AdminButton, AdminCard, AdminSelect } from "@/components/admin/admin-ui";
import ConfirmDialog from "@/components/admin/confirm-dialog";
import RichTextEditor from "@/components/admin/rich-text-editor";
import ExerciseManager from "@/features/admin/components/lesson-skills/exercise-manager";
import GrammarManager from "@/features/admin/components/lesson-skills/grammar-manager";
import HoerenManager from "@/features/admin/components/lesson-skills/hoeren-manager";
import LesenManager from "@/features/admin/components/lesson-skills/lesen-manager";
import WordManager from "@/features/admin/components/lesson-skills/word-manager";
import SpeakingManager from "@/features/admin/components/managers/speaking-manager";
import VideoManager from "@/features/admin/components/managers/video-manager";
import WritingManager from "@/features/admin/components/managers/writing-manager";
import {
  deleteSubtitles,
  lmsAdminError,
  setVideoCompetency,
  setVideoPublished,
  updateCompetency,
  uploadSubtitles,
  type AdminCompetency,
  type AdminLmsLesson,
  type AdminLmsVideo,
} from "@/features/admin/services/lms-course-service";
import { COMPETENCY_META } from "@/features/lms/competencies";
import type { CompetencyKind } from "@/features/lms/types";

import ResourceManager from "./resource-manager";
import { adminLmsKeys } from "./use-admin-lms";
import { tx } from "@/lib/i18n/tx";

const KINDS = Object.keys(COMPETENCY_META) as CompetencyKind[];

/** Nothing a student could see in this competency (text, videos, resources,
 * tasks / words / rules / exercises) — shown as a clear warning. */
export function competencyIsEmpty(c: AdminCompetency): boolean {
  const n = c.content;
  const counts = [n.videos, n.resources, n.words, n.rules, n.readings, n.listenings, n.frage?.total, n.exercises?.total, n.tasks?.total];
  return !(c.body ?? "").replace(/<[^>]+>/g, "").trim() && counts.every((x) => !x);
}

function contentSummary(c: AdminCompetency): string {
  const n = c.content;
  const parts = [
    n.words ? tx("{0} Wörter", n.words) : null,
    n.rules ? tx("{0} Regeln", n.rules) : null,
    n.readings ? tx("{0} Lesetexte", n.readings) : null,
    n.listenings ? tx("{0} Hörtexte", n.listenings) : null,
    n.frage?.total ? tx("{0}/{1} Frage", n.frage.published, n.frage.total) : null,
    n.tasks?.total ? tx("{0}/{1} Aufgaben", n.tasks.published, n.tasks.total) : null,
    n.exercises?.total ? tx("{0}/{1} Übungssets", n.exercises.published, n.exercises.total) : null,
    n.videos ? tx("{0} Videos", n.videos) : null,
    n.resources ? tx("{0} Materialien", n.resources) : null,
  ].filter(Boolean);
  return parts.length ? parts.join(" · ") : tx("kein Inhalt");
}

function ContentManager({ lessonId, kind }: { lessonId: string; kind: CompetencyKind }) {
  switch (kind) {
    case "EINFUEHRUNG":
      return (
        <div className="space-y-6">
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Videos hochladen und verwalten (alle Videos der Lektion)")}</h4>
            <VideoManager lessonId={lessonId} />
          </section>
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Frage des Themas")}</h4>
            <SpeakingManager lessonId={lessonId} kind="FRAGE" />
          </section>
        </div>
      );
    // written tasks are shown in the competency they belong to (writings.competency)
    case "WORTSCHATZ":
      return (
        <div className="space-y-6">
          <WordManager lessonId={lessonId} />
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Wortschatz-Aufgaben (schriftlich, Lehrer / KI bewertet)")}</h4>
            <WritingManager lessonId={lessonId} competency="WORTSCHATZ" />
          </section>
        </div>
      );
    case "GRAMMATIK":
      return (
        <div className="space-y-6">
          <GrammarManager lessonId={lessonId} />
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Grammatik-Aufgaben (schriftlich, Lehrer / KI bewertet)")}</h4>
            <WritingManager lessonId={lessonId} competency="GRAMMATIK" />
          </section>
        </div>
      );
    case "LESEN":
      return (
        <div className="space-y-6">
          <LesenManager lessonId={lessonId} />
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Fragen zum Text (offene Antworten, Lehrer / KI bewertet)")}</h4>
            <WritingManager lessonId={lessonId} competency="LESEN" />
          </section>
        </div>
      );
    case "HOEREN":
      return <HoerenManager lessonId={lessonId} />;
    case "SPRECHEN":
      return <SpeakingManager lessonId={lessonId} />;
    case "SCHREIBEN":
      return (
        <div className="space-y-6">
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Schreiben-Übungen (automatisch bewertet: Wortkasten, Lückentext, Sätze bauen)")}</h4>
            <ExerciseManager lessonId={lessonId} skill="SCHREIBEN" label={tx("Schreiben-Übung")} />
          </section>
          <section>
            <h4 className="mb-3 text-sm font-bold uppercase tracking-wide text-[var(--admin-text-muted)]">{tx("Freie Schreibaufgaben (Lehrer / KI bewertet)")}</h4>
            <WritingManager lessonId={lessonId} competency="SCHREIBEN" />
          </section>
        </div>
      );
    case "UEBUNGEN":
      return <ExerciseManager lessonId={lessonId} skill="UEBUNGEN" label={tx("Übungen")} />;
    case "ABSCHLUSSTEST":
      return <ExerciseManager lessonId={lessonId} skill="YAKUNIY" label={tx("Abschlusstest")} />;
    case "ZUSAMMENFASSUNG":
      return <p className="text-sm text-[var(--admin-text-secondary)]">{tx("Die Zusammenfassung zeigt dem Schüler automatisch seine Ergebnisse der Lektion; oben kann ein eigener Text ergänzt werden.")}</p>;
  }
}

function VideoRow({ video, canEdit, onDone }: { video: AdminLmsVideo; canEdit: boolean; onDone: (error?: string) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [confirmPublish, setConfirmPublish] = useState(false);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    try {
      await action();
      onDone();
    } catch (err) {
      onDone(lmsAdminError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex flex-wrap items-center gap-3 rounded-xl bg-[var(--admin-hover)] p-3" data-testid="admin-competency-video" data-video-id={video.id}>
      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold text-[var(--admin-text-primary)]">{video.title}</p>
        <p className="text-xs text-[var(--admin-text-muted)]">
          {video.file_status === "ok" ? tx("Datei vorhanden") : video.file_status === "missing" ? tx("Datei fehlt!") : tx("keine Datei")} ·{" "}
          {video.has_subtitles ? (video.subtitle_status === "ok" ? tx("Untertitel ✓") : tx("Untertitel-Datei fehlt")) : tx("keine Untertitel")}
        </p>
      </div>
      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${video.is_published ? "bg-emerald-500/10 text-emerald-500" : "bg-[var(--admin-card)] text-[var(--admin-text-muted)]"}`}>
        {video.is_published ? tx("sichtbar") : tx("Entwurf")}
      </span>
      {canEdit && (
        <div className="flex flex-wrap items-center gap-1">
          <AdminSelect value={video.competency} aria-label={tx("Kompetenz des Videos")} className="h-8 w-40 text-xs" disabled={busy}
                       onChange={(e) => run(() => setVideoCompetency(video.id, e.target.value as CompetencyKind))}>
            {KINDS.map((k) => <option key={k} value={k}>{COMPETENCY_META[k].name}</option>)}
          </AdminSelect>
          <AdminButton size="sm" variant="ghost" disabled={busy} title={video.is_published ? tx("Verbergen") : tx("Veröffentlichen")} aria-label={video.is_published ? tx("Verbergen") : tx("Veröffentlichen")}
                       onClick={() => (video.is_published ? run(() => setVideoPublished(video.id, false)) : setConfirmPublish(true))}>
            {video.is_published ? <EyeOff size={14} /> : <Eye size={14} />}
          </AdminButton>
          <AdminButton size="sm" variant="ghost" disabled={busy} title={tx("WebVTT-Untertitel hochladen")} aria-label={tx("Untertitel hochladen")} onClick={() => input.current?.click()} data-testid="admin-subtitle-upload">
            <Captions size={14} />
          </AdminButton>
          {video.has_subtitles && (
            <AdminButton size="sm" variant="ghost" disabled={busy} title={tx("Untertitel entfernen")} aria-label={tx("Untertitel entfernen")} onClick={() => run(() => deleteSubtitles(video.id))}>
              <Trash2 size={14} />
            </AdminButton>
          )}
          <input ref={input} type="file" accept=".vtt,text/vtt" className="hidden" data-testid="admin-subtitle-file"
                 onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) run(() => uploadSubtitles(video.id, f)); }} />
        </div>
      )}
      <ConfirmDialog open={confirmPublish} onOpenChange={setConfirmPublish} title={tx("Video veröffentlichen")}
        description={tx("„{0}“ wird für Schüler abspielbar.", video.title)} confirmLabel={tx("Veröffentlichen")} pendingLabel={tx("Wird veröffentlicht...")} variant="primary"
        isPending={busy} onConfirm={() => { setConfirmPublish(false); run(() => setVideoPublished(video.id, true)); }} />
    </li>
  );
}

export default function CompetencyPanel({ data, competency, canEdit, onDirtyChange }: {
  data: AdminLmsLesson;
  competency: AdminCompetency;
  canEdit: boolean;
  onDirtyChange: (dirty: boolean) => void;
}) {
  const queryClient = useQueryClient();
  const lessonId = data.lesson.id;
  const meta = COMPETENCY_META[competency.kind];
  const [body, setBody] = useState(competency.body ?? "");
  const [saved, setSaved] = useState(competency.body ?? "");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [confirm, setConfirm] = useState<"publish" | "unpublish" | null>(null);
  const dirty = body !== saved;
  const empty = competencyIsEmpty(competency);
  const videos = data.videos.filter((v) => v.competency === competency.kind);
  const resources = data.resources.filter((r) => r.competency === competency.kind);

  useEffect(() => onDirtyChange(dirty), [dirty, onDirtyChange]);

  async function run(action: () => Promise<unknown>, ok: string) {
    setBusy(true);
    setMessage(null);
    try {
      await action();
      await queryClient.invalidateQueries({ queryKey: adminLmsKeys.lesson(lessonId) });
      setMessage({ ok: true, text: ok });
      return true;
    } catch (err) {
      setMessage({ ok: false, text: lmsAdminError(err) });
      return false;
    } finally {
      setBusy(false);
    }
  }

  const Icon = meta.icon;
  return (
    <div className="space-y-6" data-testid="admin-competency-panel" data-kind={competency.kind}>
      <AdminCard className="space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--admin-primary)]/10 text-[var(--admin-primary)]"><Icon size={18} /></span>
            <div>
              <p className="text-xs font-semibold text-[var(--admin-text-muted)]">{tx("Kompetenz {0} / 10", competency.position)}</p>
              <h2 className="text-lg font-bold text-[var(--admin-text-primary)]">{meta.name}</h2>
              <p className="text-xs text-[var(--admin-text-secondary)]" data-testid="admin-competency-summary">{contentSummary(competency)}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${competency.is_published ? "bg-emerald-500/10 text-emerald-500" : "bg-[var(--admin-hover)] text-[var(--admin-text-muted)]"}`} data-testid="admin-competency-state">
              {competency.is_published ? tx("Für Schüler sichtbar") : tx("Verborgen")}
            </span>
            {canEdit && (
              <AdminButton size="sm" variant={competency.is_published ? "secondary" : "primary"} disabled={busy} data-testid="admin-competency-publish"
                           onClick={() => setConfirm(competency.is_published ? "unpublish" : "publish")}>
                {competency.is_published ? <><EyeOff size={14} />{" "}{tx("Verbergen")}</> : <><Upload size={14} />{" "}{tx("Veröffentlichen")}</>}
              </AdminButton>
            )}
          </div>
        </div>

        {empty && (
          <p className="flex items-center gap-2 rounded-xl bg-amber-500/10 p-3 text-sm text-amber-600" data-testid="admin-competency-empty">
            <AlertTriangle size={15} />{" "}{tx("Diese Kompetenz hat noch keinen Inhalt — Schüler sehen sie als „Nicht verfügbar“.")}
          </p>
        )}
        {message && <p className={`text-sm ${message.ok ? "text-emerald-500" : "text-[var(--admin-danger)]"}`} role="status" data-testid="admin-competency-message">{message.text}</p>}

        <div className="space-y-2">
          <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Text {0}", competency.kind === "EINFUEHRUNG" ? tx("(Thema und Ziele)") : competency.kind === "ZUSAMMENFASSUNG" ? tx("(Zusammenfassung)") : tx("(Erklärung, optional)"))}</p>
          {canEdit ? (
            <>
              <div data-testid="admin-competency-body"><RichTextEditor value={body} onChange={setBody} placeholder={tx("Text für die Schüler…")} /></div>
              <div className="flex items-center gap-3">
                <AdminButton size="sm" disabled={busy || !dirty} data-testid="admin-competency-save"
                             onClick={async () => { const ok = await run(() => updateCompetency(lessonId, competency.kind, { body: body.trim() ? body : null }), tx("Text gespeichert.")); if (ok) setSaved(body); }}>
                  <Save size={14} />{" "}{tx("Text speichern")}
                </AdminButton>
                {dirty && <span className="text-xs text-amber-500" data-testid="admin-unsaved">{tx("Ungespeicherte Änderungen")}</span>}
              </div>
            </>
          ) : (
            // sanitised on the server
            <div className="prose-editor rounded-xl bg-[var(--admin-hover)] p-4 text-sm" dangerouslySetInnerHTML={{ __html: competency.body || "<p>—</p>" }} />
          )}
        </div>
      </AdminCard>

      <AdminCard className="space-y-3">
        <h3 className="font-semibold text-[var(--admin-text-primary)]">{tx("Videos dieser Kompetenz")}</h3>
        {videos.length === 0 ? (
          <p className="text-sm text-[var(--admin-text-muted)]">
            {tx("Keine Videos. {0}", competency.kind === "EINFUEHRUNG" ? tx("Neue Videos unten hochladen.") : tx("Videos werden unter „Einführung“ hochgeladen und hier per Auswahl zugeordnet."))}
          </p>
        ) : (
          <ul className="space-y-2">
            {videos.map((v) => (
              <VideoRow key={v.id} video={v} canEdit={canEdit}
                        onDone={(error) => { setMessage(error ? { ok: false, text: error } : null); queryClient.invalidateQueries({ queryKey: adminLmsKeys.lesson(lessonId) }); queryClient.invalidateQueries({ queryKey: ["videos-by-lesson", lessonId] }); }} />
            ))}
          </ul>
        )}
        {competency.kind !== "EINFUEHRUNG" && data.videos.some((v) => v.competency !== competency.kind) && canEdit && (
          <p className="text-xs text-[var(--admin-text-muted)]">{tx("Andere Videos der Lektion: in ihrer Kompetenz unter „Kompetenz des Videos“ hierher verschieben.")}</p>
        )}
      </AdminCard>

      <AdminCard>
        <ContentManager lessonId={lessonId} kind={competency.kind} />
      </AdminCard>

      <AdminCard>
        <ResourceManager lessonId={lessonId} competency={competency.kind} resources={resources} canEdit={canEdit} />
      </AdminCard>

      <ConfirmDialog
        open={confirm !== null}
        onOpenChange={(o) => !o && setConfirm(null)}
        title={confirm === "publish" ? tx("{0} veröffentlichen", meta.name) : tx("{0} verbergen", meta.name)}
        description={confirm === "publish"
          ? (empty ? tx("Achtung: diese Kompetenz hat noch keinen Inhalt — Schüler sehen sie als „Nicht verfügbar“.") : tx("Die Kompetenz wird für Schüler sichtbar (sofern die Lektion veröffentlicht ist)."))
          : tx("Schüler sehen diese Kompetenz nicht mehr; ihre Reihenfolge bleibt erhalten.")}
        confirmLabel={confirm === "publish" ? tx("Veröffentlichen") : tx("Verbergen")}
        pendingLabel={tx("Wird gespeichert...")}
        variant={confirm === "publish" ? "primary" : "danger"}
        isPending={busy}
        onConfirm={async () => {
          const publish = confirm === "publish";
          setConfirm(null);
          await run(() => updateCompetency(lessonId, competency.kind, { is_published: publish }), publish ? tx("Veröffentlicht.") : tx("Verborgen."));
        }}
      />
    </div>
  );
}
