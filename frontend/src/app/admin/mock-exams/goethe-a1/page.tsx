"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Pencil } from "lucide-react";

import { AdminButton, AdminCard, AdminPageHeader } from "@/components/admin/admin-ui";
import MultilevelAnswerKeys from "@/features/admin/components/mock-exam/multilevel-answer-keys";
import MultilevelAudioClient from "@/features/admin/components/mock-exam/multilevel-audio-client";
import { RecordingRow, SectionScoring } from "@/features/admin/components/mock-exam/multilevel-scoring-admin";
import { fetchZertifikatPdf } from "@/features/admin/services/certificates-service";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { mockExamModelTestsApi } from "@/features/admin/services/mock-exam-service";
import { inGoetheOrder } from "@/features/vorbereitung/lib/goethe-a1";
import { getGoetheAdminAttempts, getGoetheAdminTests, type GoetheAdminTest } from "@/features/vorbereitung/services/goethe-a1-service";
import { getAdminAttempt } from "@/features/vorbereitung/services/multilevel-exam-service";
import type { ExamSection } from "@/features/vorbereitung/types/multilevel-exam.types";
import { openBlob } from "@/lib/save-blob";
import { tx } from "@/lib/i18n/tx";

const SECTION_DE: Record<ExamSection, string> = { get HOEREN() { return tx("Hören"); }, get LESEN() { return tx("Lesen"); }, get SCHREIBEN() { return tx("Schreiben"); }, get SPRECHEN() { return tx("Sprechen"); } };
const GRADE_DE: Record<string, string> = {
  get SEHR_GUT() { return tx("sehr gut"); }, GUT: "gut", BEFRIEDIGEND: "befriedigend", get NICHT_BESTANDEN() { return tx("nicht bestanden"); }, get PENDING() { return tx("Bewertung ausstehend"); },
};
const grade = (v: string | null | undefined) => (v ? GRADE_DE[v] ?? v : "—");
const muted = "text-xs text-[var(--admin-text-muted)]";
const TESTS_KEY = ["mock-exam-model-tests", "goethe-a1"];

// Admin → Vorbereitung → Goethe A1 Modelltest: publish state and what is missing per test, answer keys (Hören — Lesen is filled),
// Hören audio per Teil, all attempts with the AI grading of Schreiben / Sprechen and the Super Admin override (raw points 0–12).
export default function GoetheA1AdminPage() {
  const tests = useQuery({ queryKey: TESTS_KEY, queryFn: getGoetheAdminTests });
  const [selected, setSelected] = useState<string | null>(null);
  const rows = tests.data ?? [];

  return (
    <div className="space-y-6" data-testid="goethe-a1-admin">
      <AdminPageHeader
        title={tx("Goethe A1 Modelltests · Fit in Deutsch 1")}
        description={tx("60 Punkte (Hören 18 · Lesen 12 · Schreiben 12 · Sprechen 18), bestanden ab 30 mit allen vier Teilen → Zertifikat „VIZU-Academy Vorbereitung zum Goethe“. Veröffentlichen geht erst, wenn alle Hören-Lösungen und -Audios vorhanden sind.")}
      />

      <AdminCard>
        <h2 className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Modelltests")}</h2>
        {tests.isError && <p className="text-sm text-[var(--admin-danger)]">{apiErrorMessage(tests.error, tx("Modelltests konnten nicht geladen werden."))}</p>}
        {tests.data && rows.length === 0 && <p className={muted}>{tx("Das Level Goethe A1 hat noch keine Modelltests.")}</p>}
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
          {rows.map((t) => <TestCard key={t.model_test_id} test={t} />)}
        </div>
      </AdminCard>

      {rows.length > 0 && <MultilevelAnswerKeys tests={rows.map((t) => ({ id: t.model_test_id, title: t.title, status: t.status }))} />}

      <MultilevelAudioClient exam="goethe-a1" />

      <AdminCard>
        <Link href="/admin/mock-exams/goethe-a1/illustrations" className="text-sm font-semibold text-[var(--admin-accent)] hover:underline" data-testid="goethe-illustrations-link">
          {tx("Neue Illustrationen (Modelltests 1–10) prüfen →")}
        </Link>
      </AdminCard>

      <AttemptsCard selected={selected} onSelect={setSelected} />
      {selected && <AttemptDetailCard attemptId={selected} />}
    </div>
  );
}

function TestCard({ test: t }: { test: GoetheAdminTest }) {
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const published = t.status === "PUBLISHED";
  const r = t.readiness;
  const base = `/admin/mock-exams/${t.provider_id}/${t.level_id}/${t.model_test_id}`;

  async function toggle() {
    setBusy(true);
    setError(null);
    try {
      await mockExamModelTestsApi.update(t.model_test_id, { status: published ? "DRAFT" : "PUBLISHED" });
      await queryClient.invalidateQueries({ queryKey: ["mock-exam-model-tests"] });
    } catch (err) {
      setError(apiErrorMessage(err, tx("Fehlgeschlagen.")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2 rounded-lg p-3 ring-1 ring-[var(--admin-border)]" data-testid={`goethe-admin-test-${t.number}`} data-status={t.status} data-ready={r.ready ? "1" : "0"}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{t.title}</p>
          <p className={`text-xs ${published ? "text-[var(--admin-accent)]" : "text-[var(--admin-text-muted)]"}`}>
            {tx("{0} · {1} Versuche", published ? tx("Veröffentlicht") : tx("Entwurf"), t.attempts)}
          </p>
        </div>
        <div className="flex gap-1">
          <Link href={base} title={tx("Bearbeiten")} className="flex h-8 w-8 items-center justify-center rounded-md text-[var(--admin-text-muted)] hover:bg-[var(--admin-hover)]"><Pencil size={14} /></Link>
          <Link href={`${base}/preview`} title={tx("Vorschau")} className="flex h-8 w-8 items-center justify-center rounded-md text-[var(--admin-text-muted)] hover:bg-[var(--admin-hover)]"><Eye size={14} /></Link>
        </div>
      </div>
      <p className={muted} data-testid="goethe-admin-readiness">
        {tx("Lösungen {0} / {1}{2}{3}", r.keys_set, r.questions, r.missing_audio.length > 0 ? " " + tx("· {0} Hören-Teile ohne Audio", r.missing_audio.length) : " " + tx("· Audio vollständig"), r.missing_sections.length > 0 ? " " + tx("· unvollständig: {0}", r.missing_sections.join("; ")) : "")}
      </p>
      <AdminButton size="sm" variant={published ? "secondary" : "primary"} disabled={busy || (!published && !r.ready)} onClick={() => void toggle()}
        data-testid="goethe-admin-publish">
        {published ? tx("Zurück zum Entwurf") : tx("Veröffentlichen")}
      </AdminButton>
      {error && <p className="text-xs text-[var(--admin-danger)]">{error}</p>}
    </div>
  );
}

function AttemptsCard({ onSelect, selected }: { onSelect: (id: string) => void; selected: string | null }) {
  const query = useQuery({ queryKey: ["goethe-a1-admin-attempts"], queryFn: getGoetheAdminAttempts, retry: false });
  const rows = query.data ?? [];
  return (
    <AdminCard>
      <h2 className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Versuche")}</h2>
      {query.isError ? <p className={muted}>{apiErrorMessage(query.error, tx("Versuche sind nur für Content-Editoren sichtbar."))}</p>
        : rows.length === 0 ? <p className={muted}>{tx("Noch keine Versuche.")}</p> : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm text-[var(--admin-text-primary)]">
              <thead className="text-xs text-[var(--admin-text-muted)]">
                <tr><th className="py-2">{tx("Schüler")}</th><th>{tx("Test")}</th><th>{tx("Datum")}</th>{Object.values(SECTION_DE).map((s) => <th key={s}>{s} / 12</th>)}<th>{tx("Punkte")}</th><th>{tx("Prädikat")}</th></tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.attempt_id} onClick={() => onSelect(r.attempt_id)}
                    className={`cursor-pointer border-t border-[var(--admin-border)] hover:bg-[var(--admin-hover)] ${selected === r.attempt_id ? "bg-[var(--admin-hover)]" : ""}`}>
                    <td className="py-2">{r.username ?? r.email}</td>
                    <td>{r.title}</td>
                    <td>{new Date(r.started_at).toLocaleDateString("de-DE")}</td>
                    {(Object.keys(SECTION_DE) as ExamSection[]).map((k) => <td key={k}>{r.sections[k]?.score ?? "—"}</td>)}
                    <td className="font-semibold">{r.total_score ?? "—"} / {r.max_score}</td>
                    <td>{r.status === "IN_PROGRESS" ? tx("läuft") : grade(r.result_level)}{r.certificate?.available ? " " + tx("· Zertifikat") : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </AdminCard>
  );
}

function AttemptDetailCard({ attemptId }: { attemptId: string }) {
  const queryClient = useQueryClient();
  const { data: d } = useQuery({ queryKey: ["goethe-a1-admin-attempt", attemptId], queryFn: () => getAdminAttempt(attemptId) });
  const [error, setError] = useState<string | null>(null);
  if (!d) return null;
  const cert = d.certificate;
  return (
    <AdminCard>
      <h2 className="text-sm font-semibold text-[var(--admin-text-primary)]">{d.username ?? d.email} · {d.title}</h2>
      <p className={muted}>
        {tx("{0} · Status {1} · {2} / {3} Punkte · {4}", new Date(d.started_at).toLocaleString("de-DE"), d.status, d.total_score ?? "—", d.max_score, grade(d.result_level))}
      </p>
      <p className={`mb-4 mt-1 flex flex-wrap items-center gap-2 ${muted}`}>
        {tx("Zertifikat:")}{" "}
        {cert?.available && cert.item_id ? (
          <>
            <span className="font-mono text-[var(--admin-text-primary)]">{cert.number}</span>
            <AdminButton size="sm" variant="secondary" data-testid="admin-certificate-pdf"
              onClick={async () => {
                setError(null);
                try {
                  openBlob(await fetchZertifikatPdf(cert.item_id!));
                } catch (e) {
                  setError(apiErrorMessage(e, tx("Zertifikat konnte nicht geladen werden.")));
                }
              }}>PDF</AdminButton>
          </>
        ) : <span>{cert?.reason === "NOT_PASSED" ? tx("nicht bestanden — kein Zertifikat") : tx("noch nicht alle Teile bewertet")}</span>}
        {error && <span className="text-red-500">{error}</span>}
      </p>
      <div className="grid gap-4 lg:grid-cols-2">
        {inGoetheOrder(d.sections).map((s) => (
          <div key={s.type} className="rounded-lg p-3 ring-1 ring-[var(--admin-border)]">
            <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("{0}: {1} / {2} → {3} / {4} Punkte", SECTION_DE[s.type], s.score ?? "—", s.max, s.points ?? "—", s.points_max)}</p>
            <p className={muted}>{s.status}{s.raw_max ? " " + tx("· {0} / {1} richtig", s.raw_points, s.raw_max) : ""}</p>
            {s.type === "SCHREIBEN" && d.writings.map((w, i) => (
              <div key={i} className="mt-2 rounded-md bg-white/[0.02] p-2 text-xs">
                <p className="font-semibold text-[var(--admin-text-primary)]">{tx("{0} · {1} Wörter", w.teil, w.word_count)}</p>
                <p className="mt-1 whitespace-pre-line text-[var(--admin-text-primary)]">{w.answer_text}</p>
              </div>
            ))}
            {s.type === "SPRECHEN" && d.recordings.map((r) => <RecordingRow key={r.submission_id} id={r.submission_id} label={r.teil} />)}
            <SectionScoring key={`${s.type}-${s.score}-${s.override_score}-${s.ai_status}`} attemptId={d.attempt_id} s={s}
              onChanged={async () => {
                await queryClient.invalidateQueries({ queryKey: ["goethe-a1-admin-attempt", attemptId] });
                await queryClient.invalidateQueries({ queryKey: ["goethe-a1-admin-attempts"] });
              }} />
          </div>
        ))}
      </div>
    </AdminCard>
  );
}
