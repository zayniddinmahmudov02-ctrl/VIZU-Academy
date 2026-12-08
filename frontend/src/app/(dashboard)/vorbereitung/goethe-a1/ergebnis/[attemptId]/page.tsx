"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Award, Download, Loader2 } from "lucide-react";

import { fetchMyCertificatePdf } from "@/features/certificates/services/my-certificates-service";
import AiEvaluationDetails from "@/features/vorbereitung/components/multilevel/ai-evaluation-details";
import AnswerReview from "@/features/vorbereitung/components/multilevel/answer-review";
import { gradeTone, inGoetheOrder, points } from "@/features/vorbereitung/lib/goethe-a1";
import { formatDuration, SECTION_LABEL_KEY } from "@/features/vorbereitung/lib/multilevel-labels";
import { getResult } from "@/features/vorbereitung/services/multilevel-exam-service";
import type { ExamResult, ResultSection } from "@/features/vorbereitung/types/multilevel-exam.types";
import { useTranslation } from "@/lib/i18n/use-translation";
import { openBlob } from "@/lib/save-blob";

// Result of a finished Goethe A1 Modelltest — all numbers from the server: total / 60 with its Prädikat (passed from 30), the four parts
// (raw 0–12 → result points), the certificate of a passed test, the AI assessment of Schreiben / Sprechen and the Lesen / Hören answers.
export default function GoetheA1ResultPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const { t } = useTranslation();
  const { data: result, isError } = useQuery({
    queryKey: ["goethe-a1-result", attemptId],
    queryFn: () => getResult(attemptId),
    refetchInterval: (query) => query.state.data?.sections.some((s) => s.ai_status === "PENDING" || s.ai_status === "RUNNING") ? 3000 : false,
  });

  return (
    <div className="mx-auto max-w-3xl space-y-6" data-testid="exam-result">
      <Link href="/vorbereitung/goethe-a1" className="inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-accent-blue">
        <ArrowLeft size={16} /> {t("goetheA1.back")}
      </Link>
      {isError && <p className="text-sm text-text-secondary">{t("multilevelExam.resultsAfterFinish")}</p>}
      {result && (
        <>
          <header className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border sm:p-6">
            <p className="text-sm text-text-muted">{t("multilevelExam.resultTitle")} · {result.title}</p>
            <div className="mt-3 flex flex-wrap items-end gap-x-6 gap-y-3">
              <div>
                <p className="text-xs uppercase text-text-muted">{t("goetheA1.score")}</p>
                <p className="text-3xl font-bold text-text-primary" data-testid="total-score">
                  {result.total_score ?? "—"} <span className="text-base font-medium text-text-muted">/ {result.max_score}</span>
                </p>
              </div>
              <div>
                <p className="text-xs uppercase text-text-muted">{t("goetheA1.grade")}</p>
                <span className={`mt-1 inline-block rounded-full px-3 py-1 text-lg font-bold ${gradeTone(result.result_level)}`} data-testid="overall-level">
                  {t(`goetheA1.grade${result.result_level ?? "PENDING"}`)}
                </span>
              </div>
              <div className="text-sm text-text-secondary">
                <p>{t("multilevelExam.date")}: {new Date(result.submitted_at ?? result.started_at).toLocaleDateString("de-DE")}</p>
                <p>{t("multilevelExam.duration")}: {formatDuration(result.duration_seconds)}</p>
              </div>
            </div>
            <p className="mt-3 text-xs text-text-muted">{t("goetheA1.passRule", { pass: result.pass_points ?? 15, max: result.sections[0]?.points_max ?? 25 })}</p>
            {result.total_score === null && <p className="mt-1 text-xs text-text-muted" data-testid="final-pending">{t("goetheA1.totalPending")}</p>}
          </header>

          <CertificateCard result={result} />

          <div className="grid gap-3 sm:grid-cols-2">
            {inGoetheOrder(result.sections).map((s) => <SectionCard key={s.type} s={s} />)}
          </div>

          {inGoetheOrder(result.sections).filter((s) => s.review?.length).map((s) => <AnswerReview key={s.type} section={s} />)}
          <p className="text-xs text-text-muted">{t("goetheA1.disclaimer")}</p>
        </>
      )}
    </div>
  );
}

function CertificateCard({ result }: { result: ExamResult }) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const cert = result.certificate;
  if (!cert || result.status === "IN_PROGRESS") return null;

  async function download() {
    if (!cert.item_id) return;
    setBusy(true);
    setError(false);
    try {
      openBlob(await fetchMyCertificatePdf(cert.item_id), `VIZU-Zertifikat-Goethe-A1-${cert.number}.pdf`);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border" data-testid="goethe-certificate" data-available={cert.available ? "1" : "0"}>
      <h2 className="flex items-center gap-2 text-base font-semibold text-text-primary"><Award size={18} className="shrink-0 text-warning" /> {t("goetheA1.certificateTitle")}</h2>
      {cert.available ? (
        <div className="mt-2 space-y-2 text-sm">
          <p className="text-text-primary">{t("goetheA1.certificateReady")}</p>
          <p className="text-text-secondary">{t("multilevelExam.certificateNumber")}: <span className="break-all font-mono text-xs text-text-primary" data-testid="goethe-certificate-number">{cert.number}</span></p>
          <button onClick={() => void download()} disabled={busy} data-testid="goethe-certificate-download"
            className="inline-flex items-center gap-1.5 rounded-full bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:bg-accent-blue-hover disabled:opacity-50">
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />} {t("multilevelExam.certificateDownload")}
          </button>
          <p className="text-xs text-text-muted">{t("multilevelExam.certificateInList")}</p>
          {error && <p className="text-xs text-danger" role="alert">{t("multilevelExam.certificateError")}</p>}
        </div>
      ) : (
        <p className="mt-2 text-sm text-text-secondary" data-testid="goethe-certificate-reason">
          {t(cert.reason === "NOT_PASSED" ? "goetheA1.certificateNOT_PASSED" : "goetheA1.certificateNOT_GRADED")}
        </p>
      )}
    </section>
  );
}

function SectionCard({ s }: { s: ResultSection }) {
  const { t } = useTranslation();
  return (
    <div className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border" data-testid={`result-${s.type}`}>
      <p className="text-sm font-semibold text-text-primary">{t(SECTION_LABEL_KEY[s.type])}</p>
      {s.awaiting_grading || s.score === null ? (
        <p className="mt-2 text-sm text-text-muted">
          {s.ai_status === "FAILED" ? t("multilevelExam.aiEvaluationFailed")
            : s.ai_status === "NEEDS_ADMIN" ? t("multilevelExam.aiReviewNeeded") : t("multilevelExam.awaiting")}
        </p>
      ) : (
        <>
          <p className="mt-2 text-2xl font-bold text-text-primary" data-testid="section-points">
            {points(s.points)} <span className="text-sm font-medium text-text-muted">/ {s.points_max}</span>
            {s.passed != null && (
              <span className={`ml-2 rounded-full px-2 py-0.5 align-middle text-xs font-semibold ${s.passed ? "bg-success/15 text-success" : "bg-danger/15 text-danger"}`} data-testid="section-passed" data-passed={s.passed ? "1" : "0"}>
                {t(s.passed ? "goetheA1.sectionPassed" : "goetheA1.sectionFailed")}
              </span>
            )}
          </p>
          <p className="mt-1 text-xs text-text-muted">{t("goetheA1.rawPoints", { raw: s.score, max: s.max })}</p>
        </>
      )}
      {s.feedback && <p className="mt-2 whitespace-pre-line text-xs text-text-secondary">{t("multilevelExam.feedback")}: {s.feedback}</p>}
      {s.evaluation && <AiEvaluationDetails evaluation={s.evaluation} open={false} />}
    </div>
  );
}
