"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Pencil } from "lucide-react";

import { AdminButton, AdminCard, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import MultilevelAnswerKeys from "@/features/admin/components/mock-exam/multilevel-answer-keys";
import { RecordingRow, ScoringSettingsCard, SectionScoring } from "@/features/admin/components/mock-exam/multilevel-scoring-admin";
import { useCrudList } from "@/features/admin/hooks/use-crud";
import { fetchZertifikatPdf } from "@/features/admin/services/certificates-service";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { mockExamLevelsApi, mockExamModelTestsApi, mockExamProvidersApi } from "@/features/admin/services/mock-exam-service";
import {
  getAdminAttempt,
  getAdminAttempts,
  getStatistics,
} from "@/features/vorbereitung/services/multilevel-exam-service";
import type { AdminAttemptDetail, ExamSection } from "@/features/vorbereitung/types/multilevel-exam.types";
import { openBlob } from "@/lib/save-blob";
import { tx } from "@/lib/i18n/tx";

const SECTION_DE: Record<ExamSection, string> = { get LESEN() { return tx("Lesen"); }, get HOEREN() { return tx("Hören"); }, get SCHREIBEN() { return tx("Schreiben"); }, get SPRECHEN() { return tx("Sprechen"); } };
const LEVEL_DE: Record<string, string> = { get NICHT_BESTANDEN() { return tx("Unter B1"); }, get UNGEKLAERT() { return tx("Ungeklärt"); }, get PENDING() { return tx("Bewertung ausstehend"); } };
const CERT_REASON_DE: Record<string, string> = {
  get NOT_GRADED() { return tx("noch nicht alle vier bewertet"); }, get INCOMPLETE() { return tx("nicht alle vier Fertigkeiten bewertbar"); }, get OTHER_RULE() { return tx("Gesamtregel ist nicht der Durchschnitt"); },
  get BELOW_B1() { return tx("unter B1 — kein Zertifikat"); },
};
const level = (v: string | null | undefined) => (v ? LEVEL_DE[v] ?? v : "—");

// Admin → Vorbereitung → National Zertifikat → Multilevel B1–C1: Modelltests, statistics, scoring settings (tables, bands, overall rule —
// Super Admin), all attempts with the AI grading of Schreiben / Sprechen and the Super Admin override of any section (reason + history).
export default function MultilevelAdminPage() {
  const { data: providers } = useCrudList("mock-exam-providers", mockExamProvidersApi);
  const provider = providers?.find((p) => p.code === "NATIONAL");
  const { data: levels } = useCrudList("mock-exam-levels", mockExamLevelsApi, provider ? { provider_id: provider.id } : undefined);
  const level_ = levels?.find((l) => l.title === "Multilevel B1–C1");
  const { data: tests } = useCrudList("mock-exam-model-tests", mockExamModelTestsApi, level_ ? { level_id: level_.id } : undefined);
  const [selected, setSelected] = useState<string | null>(null);

  // archived old versions of a Modelltest are not listed here (their attempts and results stay in "Versuche")
  const sorted = level_ ? [...(tests ?? [])].filter((t) => t.level_id === level_.id && t.status !== "ARCHIVED").sort((a, b) => a.sort_order - b.sort_order) : [];

  return (
    <div className="space-y-6">
      <AdminPageHeader
        title={tx("Multilevel B1–C1 · National Zertifikat")}
        description={tx("Modelltests, Prüfungsergebnisse, Bewertung von Schreiben / Sprechen und Bewertungsregeln. Schüler wählen kein Niveau — das Ergebnis wird automatisch bestimmt.")}
      />

      <AdminCard>
        <h2 className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Modelltests")}</h2>
        {!level_ && <p className="text-sm text-[var(--admin-text-muted)]">{tx("Level „Multilevel B1–C1“ nicht gefunden.")}</p>}
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
          {sorted.map((t) => (
            <div key={t.id} className="flex items-center justify-between gap-2 rounded-lg p-3 ring-1 ring-[var(--admin-border)]">
              <div>
                <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{t.title}</p>
                <p className={`text-xs ${t.status === "PUBLISHED" ? "text-[var(--admin-accent)]" : "text-[var(--admin-text-muted)]"}`}>
                  {t.status === "PUBLISHED" ? tx("Veröffentlicht") : t.status === "DRAFT" ? tx("Entwurf") : t.status}
                </p>
              </div>
              <div className="flex gap-1">
                <Link href={`/admin/mock-exams/${provider!.id}/${level_!.id}/${t.id}`} title={tx("Bearbeiten")}
                  className="flex h-8 w-8 items-center justify-center rounded-md text-[var(--admin-text-muted)] hover:bg-[var(--admin-hover)]"><Pencil size={14} /></Link>
                <Link href={`/admin/mock-exams/${provider!.id}/${level_!.id}/${t.id}/preview`} title={tx("Vorschau")}
                  className="flex h-8 w-8 items-center justify-center rounded-md text-[var(--admin-text-muted)] hover:bg-[var(--admin-hover)]"><Eye size={14} /></Link>
              </div>
            </div>
          ))}
        </div>
      </AdminCard>

      {sorted.length > 0 && <MultilevelAnswerKeys tests={sorted.map((t) => ({ id: t.id, title: t.title, status: t.status }))} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <StatisticsCard />
        <ScoringSettingsCard />
      </div>

      <AttemptsCard onSelect={setSelected} selected={selected} />
      {selected && <AttemptDetailCard attemptId={selected} />}
    </div>
  );
}

function StatisticsCard() {
  const { data: s } = useQuery({ queryKey: ["multilevel-statistics"], queryFn: getStatistics });
  return (
    <AdminCard>
      <h2 className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Statistik")}</h2>
      {s && (
        <div className="space-y-3 text-sm text-[var(--admin-text-primary)]">
          <p>{tx("Versuche: {0} · beendet: {1} · vollständig bewertet: {2}", s.attempts, s.finished, s.graded)}</p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {(Object.keys(SECTION_DE) as ExamSection[]).map((k) => (
              <div key={k} className="rounded-lg p-2 ring-1 ring-[var(--admin-border)]">
                <p className="text-xs text-[var(--admin-text-muted)]">{SECTION_DE[k]}</p>
                <p className="font-semibold">{s.sections[k]?.average ?? "—"} / 75</p>
                <p className="text-xs text-[var(--admin-text-muted)]">n = {s.sections[k]?.count ?? 0}</p>
              </div>
            ))}
          </div>
          <p className="text-xs text-[var(--admin-text-muted)]">
            {tx("Niveaus:")}{" "}{Object.entries(s.levels).map(([k, v]) => `${level(k)} ${v}`).join(" · ") || "—"}
          </p>
          {s.tests.length > 0 && (
            <ul className="text-xs text-[var(--admin-text-muted)]">
              {s.tests.map((t) => <li key={t.model_test_id}>{tx("{0}: {1} Versuche, Ø {2} / 300", t.title, t.attempts, t.average_total ?? "—")}</li>)}
            </ul>
          )}
        </div>
      )}
    </AdminCard>
  );
}

function AttemptsCard({ onSelect, selected }: { onSelect: (id: string) => void; selected: string | null }) {
  const [status, setStatus] = useState("");
  const { data: rows = [] } = useQuery({
    queryKey: ["multilevel-admin-attempts", status],
    queryFn: () => getAdminAttempts(status ? { status } : {}),
  });
  return (
    <AdminCard>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Versuche")}</h2>
        <div className="w-56">
          <AdminSelect value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">{tx("Alle")}</option>
            <option value="SUBMITTED">{tx("Bewertung ausstehend")}</option>
            <option value="GRADED">{tx("Bewertet")}</option>
            <option value="IN_PROGRESS">{tx("Läuft")}</option>
            <option value="CANCELLED">{tx("Abgebrochen")}</option>
          </AdminSelect>
        </div>
      </div>
      {rows.length === 0 ? (
        <p className="text-sm text-[var(--admin-text-muted)]">{tx("Noch keine Versuche.")}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm text-[var(--admin-text-primary)]">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr><th className="py-2">{tx("Schüler")}</th><th>{tx("Test")}</th><th>{tx("Datum")}</th>{Object.values(SECTION_DE).map((s) => <th key={s}>{s}</th>)}<th>Ø / 75</th><th>{tx("Summe")}</th><th>{tx("Niveau")}</th></tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.attempt_id} onClick={() => onSelect(r.attempt_id)}
                  className={`cursor-pointer border-t border-[var(--admin-border)] hover:bg-[var(--admin-hover)] ${selected === r.attempt_id ? "bg-[var(--admin-hover)]" : ""}`}>
                  <td className="py-2">{r.username ?? r.email}</td>
                  <td>{r.title}</td>
                  <td>{new Date(r.started_at).toLocaleDateString("de-DE")}</td>
                  {(Object.keys(SECTION_DE) as ExamSection[]).map((k) => <td key={k}>{r.sections[k]?.no_key ? tx("ohne Lösung") : r.sections[k]?.score ?? "—"}</td>)}
                  <td className="font-semibold" data-testid="admin-final-score">{r.final_score ?? "—"}</td>
                  <td>{r.total_score ?? "—"} / {r.max_score ?? 300}</td>
                  <td>{r.status === "IN_PROGRESS" ? tx("läuft") : r.status === "CANCELLED" ? tx("abgebrochen") : level(r.result_level)}{r.certificate?.available ? " " + tx("· Zertifikat") : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AdminCard>
  );
}

/** The attempt's automatic certificate (B1 / B2 / C1): number + PDF through the Zertifikate endpoint, or why there is none. */
function CertificateLine({ attemptId, cert }: { attemptId: string; cert: AdminAttemptDetail["certificate"] | undefined }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!cert) return null;
  async function open() {
    if (!cert?.item_id) return;
    setBusy(true);
    setError(null);
    try {
      openBlob(await fetchZertifikatPdf(cert.item_id));
    } catch (e) {
      setError(apiErrorMessage(e, tx("Zertifikat konnte nicht geladen werden.")));
    } finally {
      setBusy(false);
    }
  }
  return (
    <p className="mb-4 mt-1 flex flex-wrap items-center gap-2 text-xs text-[var(--admin-text-muted)]" data-testid={`admin-certificate-${attemptId}`}>
      {tx("Zertifikat:")}{" "}
      {cert.available ? (
        <>
          {tx("{0} · Niveau {1}", <span className="font-mono text-[var(--admin-text-primary)]">{cert.number}</span>, cert.level)}
          <AdminButton size="sm" variant="secondary" onClick={open} disabled={busy} data-testid="admin-certificate-pdf">PDF</AdminButton>
        </>
      ) : (
        <span>{CERT_REASON_DE[cert.reason ?? ""] ?? "—"}</span>
      )}
      {error && <span className="text-red-500">{error}</span>}
    </p>
  );
}

function AttemptDetailCard({ attemptId }: { attemptId: string }) {
  const queryClient = useQueryClient();
  const { data: d } = useQuery({ queryKey: ["multilevel-admin-attempt", attemptId], queryFn: () => getAdminAttempt(attemptId) });
  if (!d) return null;
  return (
    <AdminCard>
      <h2 className="text-sm font-semibold text-[var(--admin-text-primary)]">{d.username ?? d.email} · {d.title}</h2>
      <p className="text-xs text-[var(--admin-text-muted)]">
        {tx("{0} · Status {1} · Gesamtergebnis (Ø der vier) {2} / {3} · Summe {4} / {5} · Niveau {6}", new Date(d.started_at).toLocaleString("de-DE"), d.status, d.final_score ?? "—", d.final_max ?? 75, d.total_score ?? "—", d.max_score ?? 300, level(d.result_level))}
      </p>
      <CertificateLine attemptId={attemptId} cert={d.certificate} />
      <div className="grid gap-4 lg:grid-cols-2">
        {d.sections.map((s) => (
          <div key={s.type} className="rounded-lg p-3 ring-1 ring-[var(--admin-border)]">
            <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{SECTION_DE[s.type]}: {s.score ?? "—"} / 75 · {level(s.level)}</p>
            <p className="text-xs text-[var(--admin-text-muted)]">{s.status}{s.raw_max ? " " + tx("· {0} / {1} richtig", s.raw_points, s.raw_max) : ""}</p>
            {s.type === "SCHREIBEN" && d.writings.map((w, i) => (
              <div key={i} className="mt-2 rounded-md bg-white/[0.02] p-2 text-xs">
                <p className="font-semibold text-[var(--admin-text-primary)]">{tx("{0} · {1} Wörter{2}", w.teil, w.word_count, w.word_limit ? " " + tx("(Ziel ~{0})", w.word_limit) : "")}</p>
                {w.rubric && <p className="mt-1 whitespace-pre-line text-[var(--admin-text-muted)]">{tx("Kriterien: {0}", w.rubric)}</p>}
                <p className="mt-1 whitespace-pre-line text-[var(--admin-text-primary)]">{w.answer_text}</p>
                {w.teacher_score != null && (
                  <p className="mt-1 text-amber-500" data-testid="old-teacher-score">
                    {tx("Alte Lehrer-Bewertung dieser Aufgabe: {0}{1} (andere Skala, bitte von Hand übernehmen)", w.teacher_score, w.teacher_feedback ? ` — ${w.teacher_feedback}` : "")}
                  </p>
                )}
              </div>
            ))}
            {s.type === "SPRECHEN" && d.recordings.map((r) => <RecordingRow key={r.submission_id} id={r.submission_id} label={r.teil} />)}
            <SectionScoring key={`${s.type}-${s.score}-${s.override_score}-${s.ai_status}`} attemptId={d.attempt_id} s={s}
              onChanged={async () => {
                await queryClient.invalidateQueries({ queryKey: ["multilevel-admin-attempt", attemptId] });
                await queryClient.invalidateQueries({ queryKey: ["multilevel-admin-attempts"] });
                await queryClient.invalidateQueries({ queryKey: ["multilevel-statistics"] });
              }} />
          </div>
        ))}
      </div>
    </AdminCard>
  );
}
