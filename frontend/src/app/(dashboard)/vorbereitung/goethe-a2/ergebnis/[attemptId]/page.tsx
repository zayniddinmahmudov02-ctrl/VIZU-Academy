"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Award, Check, Download, Loader2, X } from "lucide-react";

import { fetchMyCertificatePdf } from "@/features/certificates/services/my-certificates-service";
import AiEvaluationDetails from "@/features/vorbereitung/components/multilevel/ai-evaluation-details";
import AnswerReview from "@/features/vorbereitung/components/multilevel/answer-review";
import GoetheA2Footer from "@/features/vorbereitung/components/goethe-a2-footer";
import { points } from "@/features/vorbereitung/lib/goethe-a1";
import { gradeToneA2, inGoetheA2Order } from "@/features/vorbereitung/lib/goethe-a2";
import { formatDuration, SECTION_LABEL_KEY } from "@/features/vorbereitung/lib/multilevel-labels";
import { getResult } from "@/features/vorbereitung/services/multilevel-exam-service";
import type { ExamResult, ResultSection } from "@/features/vorbereitung/types/multilevel-exam.types";
import { useTranslation } from "@/lib/i18n/use-translation";
import { openBlob } from "@/lib/save-blob";

// Result of a finished Goethe A2 Modelltest — all numbers from the server: total / 100 with its Prädikat, the three pass conditions (total 60, written 45,
// spoken 15) with the exact points, the certificate of a passed exam, the four parts (right answers → points, Schreiben / Sprechen by the AI), the answers and — only now — the transcripts.
export default function GoetheA2ResultPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const { t } = useTranslation();
  const { data: result, isError } = useQuery({
    queryKey: ["goethe-a2-result", attemptId],
    queryFn: () => getResult(attemptId),
    refetchInterval: (query) => query.state.data?.sections.some((s) => s.ai_status === "PENDING" || s.ai_status === "RUNNING") ? 3000 : false,
  });

  return (
    <div className="mx-auto max-w-3xl space-y-6" data-testid="exam-result">
      <Link href="/vorbereitung/goethe-a2" className="inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-accent-blue">
        <ArrowLeft size={16} /> {t("goetheA2.back")}
      </Link>
      {isError && <p className="text-sm text-text-secondary">{t("multilevelExam.resultsAfterFinish")}</p>}
      {result && (
        <>
          <header className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border sm:p-6">
            <p className="text-sm text-text-muted">{t("multilevelExam.resultTitle")} · {result.title}</p>
            <div className="mt-3 flex flex-wrap items-end gap-x-6 gap-y-3">
              <div>
                <p className="text-xs uppercase text-text-muted">{t("goetheA2.score")}</p>
                <p className="text-3xl font-bold text-text-primary" data-testid="total-score">
                  {result.total_score ?? "—"} <span className="text-base font-medium text-text-muted">/ {result.max_score}</span>
                </p>
              </div>
              <div>
                <p className="text-xs uppercase text-text-muted">{t("goetheA2.grade")}</p>
                <span className={`mt-1 inline-block rounded-full px-3 py-1 text-lg font-bold ${gradeToneA2(result.result_level)}`} data-testid="overall-level">
                  {t(`goetheA2.grade${result.result_level ?? "PENDING"}`)}
                </span>
              </div>
              <div className="text-sm text-text-secondary">
                <p>{t("multilevelExam.date")}: {new Date(result.submitted_at ?? result.started_at).toLocaleDateString("de-DE")}</p>
                <p>{t("multilevelExam.duration")}: {formatDuration(result.duration_seconds)}</p>
              </div>
            </div>
            {result.total_score === null && <p className="mt-3 text-xs text-text-muted" data-testid="final-pending">{t("goetheA2.totalPending")}</p>}
          </header>

          <PassConditions result={result} />

          <CertificateCard result={result} />

          <div className="grid gap-3 sm:grid-cols-2">
            {inGoetheA2Order(result.sections).map((s) => <SectionCard key={s.type} s={s} />)}
          </div>

          {inGoetheA2Order(result.sections).filter((s) => s.review?.length).map((s) => <AnswerReview key={s.type} section={s} goethe />)}
          {inGoetheA2Order(result.sections).filter((s) => s.transcripts?.length).map((s) => (
            <details key={s.type} className="rounded-2xl bg-surface-card p-4 ring-1 ring-surface-border sm:p-5" data-testid="transcripts">
              <summary className="cursor-pointer text-sm font-semibold text-text-primary">{t("goetheA2.transcripts")}</summary>
              <div className="mt-3 space-y-3">
                {s.transcripts!.map((x) => (
                  <div key={x.teil}>
                    <p className="text-xs font-bold uppercase tracking-wide text-text-muted">{x.teil}</p>
                    <p className="mt-1 whitespace-pre-line break-words text-sm text-text-secondary">{x.text}</p>
                  </div>
                ))}
              </div>
            </details>
          ))}
          <p className="text-xs text-text-muted">{t("goetheA2.aiNote")}</p>
        </>
      )}
      <GoetheA2Footer />
    </div>
  );
}

/** total ≥ 60 of 100 · written (Lesen + Hören + Schreiben) ≥ 45 of 75 · Sprechen ≥ 15 of 25 — each with the exact points, decided by the server */
function PassConditions({ result }: { result: ExamResult }) {
  const { t } = useTranslation();
  const a2 = result.a2;
  if (!a2) return null;
  const rows = [
    { key: "total", label: t("goetheA2.condTotal"), value: a2.total_points, need: a2.rule.total, max: a2.rule.total_max, ok: a2.total_ok },
    { key: "written", label: t("goetheA2.condWritten"), value: a2.written_points, need: a2.rule.written, max: a2.rule.written_max, ok: a2.written_ok },
    { key: "speaking", label: t("goetheA2.condSpeaking"), value: a2.speaking_points, need: a2.rule.speaking, max: a2.rule.speaking_max, ok: a2.speaking_ok },
  ];
  return (
    <section className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border" data-testid="pass-conditions">
      <h2 className="text-sm font-semibold text-text-primary">{t("goetheA2.conditions")}</h2>
      <ul className="mt-3 space-y-2 text-sm">
        {rows.map((r) => (
          <li key={r.key} className="flex flex-wrap items-center justify-between gap-2" data-testid={`condition-${r.key}`} data-ok={r.value === null ? "" : r.ok ? "1" : "0"}>
            <span className="text-text-secondary">{r.label} · {t("goetheA2.condNeed", { need: r.need })}</span>
            <span className="flex items-center gap-2 font-semibold text-text-primary">
              {points(r.value)} / {r.max}
              {r.value !== null && (r.ok ? <Check size={16} className="text-success" aria-label={t("goetheA2.sectionPassed")} /> : <X size={16} className="text-danger" aria-label={t("goetheA2.sectionFailed")} />)}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** The certificate of a passed exam (built on the server from this attempt) or why there is none yet. */
function CertificateCard({ result }: { result: ExamResult }) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const cert = result.certificate;
  if (!cert || result.status === "IN_PROGRESS") return null;

  async function download() {
    if (!cert?.item_id) return;
    setBusy(true);
    setError(false);
    try {
      openBlob(await fetchMyCertificatePdf(cert.item_id), `VIZU-Zertifikat-Goethe-A2-${cert.number}.pdf`);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border" data-testid="goethe-certificate" data-available={cert.available ? "1" : "0"}>
      <h2 className="flex items-center gap-2 text-base font-semibold text-text-primary"><Award size={18} className="shrink-0 text-warning" /> {t("goetheA2.certificateTitle")}</h2>
      {cert.available ? (
        <div className="mt-2 space-y-2 text-sm">
          <p className="text-text-primary">{t("goetheA2.certificateReady")}</p>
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
          {t(cert.reason === "NOT_PASSED" ? "goetheA2.certificateNOT_PASSED" : "goetheA2.certificateNOT_GRADED")}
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
          </p>
          <p className="mt-1 text-xs text-text-muted">{t(s.type === "LESEN" || s.type === "HOEREN" ? "goetheA2.rightAnswers" : "goetheA2.rawPoints", { raw: s.score, max: s.max })}</p>
        </>
      )}
      {s.feedback && <p className="mt-2 whitespace-pre-line text-xs text-text-secondary">{t("multilevelExam.feedback")}: {s.feedback}</p>}
      {s.evaluation && <AiEvaluationDetails evaluation={s.evaluation} open={false} />}
    </div>
  );
}
