"use client";

import Link from "next/link";
import { Coins, PartyPopper, RotateCcw } from "lucide-react";

import type { Report } from "@/features/dialog/lib/types";
import { useTranslation } from "@/lib/i18n/use-translation";

const box = "rounded-card bg-surface-card p-4 ring-1 ring-surface-border";

function Stat({ label, value, testid }: { label: string; value: string | number; testid: string }) {
  return (
    <div className="rounded-lg bg-surface-hover p-3 text-center">
      <p className="text-xl font-extrabold text-text-primary" data-testid={testid}>{value}</p>
      <p className="text-[11px] text-text-muted">{label}</p>
    </div>
  );
}

/** The final report of a completed dialogue. Every number comes from the server (the session is only `completed` there). */
export default function ReportView({ report, score, rewardVc = null, onAgain }: { report: Report | null; score: number | null; rewardVc?: number | null; onAgain: () => void }) {
  const { t, language } = useTranslation();
  const uz = language !== "de";
  const finalScore = report?.score ?? score;
  const pron = report?.pronunciation;

  return (
    <section className="mx-auto w-full max-w-3xl space-y-4" data-testid="dialog-report">
      <div className="space-y-1 text-center">
        <PartyPopper className="mx-auto text-accent-gold" size={36} aria-hidden="true" />
        <h2 className="text-xl font-extrabold text-text-primary">{t("dialog.reportTitle")}</h2>
        <p className="text-sm text-text-secondary">{t("dialog.reportLead")}</p>
        {rewardVc ? (
          <p className="mx-auto inline-flex items-center gap-2 rounded-full bg-accent-gold/15 px-4 py-1.5 text-sm font-bold text-text-primary ring-1 ring-accent-gold/40" data-testid="dialog-reward">
            <Coins size={16} className="text-accent-gold" aria-hidden="true" /> {t("dialog.rewardVc", { n: rewardVc })}
          </p>
        ) : null}
      </div>

      {report && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label={t("dialog.rScore")} value={finalScore ?? "–"} testid="report-score" />
            <Stat label={t("dialog.rCompletion")} value={`${report.completion_percent} %`} testid="report-completion" />
            <Stat label={t("dialog.rFirstTry")} value={`${report.correct_first_try}/${report.turns_total}`} testid="report-first-try" />
            <Stat label={t("dialog.rRetries")} value={report.retries} testid="report-retries" />
          </div>
          {(report.assisted > 0 || report.typed > 0) && (
            <p className="text-center text-xs text-text-muted">
              {report.assisted > 0 && <span>{t("dialog.rAssisted")}: {report.assisted}</span>}
              {report.assisted > 0 && report.typed > 0 && " · "}
              {report.typed > 0 && <span>{t("dialog.rTyped")}: {report.typed}</span>}
              {report.duration_seconds ? ` · ${t("dialog.rDuration", { n: Math.max(1, Math.round(report.duration_seconds / 60)) })}` : ""}
            </p>
          )}

          <div className={box}>
            <h3 className="text-sm font-bold text-text-primary">{t("dialog.rPron")}</h3>
            <p className="mt-1 text-sm text-text-secondary" data-testid="report-pron">
              {pron?.provider_avg != null
                ? t("dialog.rPronProvider", { n: pron.provider_avg })
                : pron?.word_accuracy_avg != null
                  ? t("dialog.rPronMatch", { n: pron.word_accuracy_avg })
                  : "–"}
            </p>
            {pron?.provider_avg == null && <p className="mt-1 text-xs text-text-muted">{t("dialog.matchOnly")}</p>}
          </div>

          <div className={box}>
            <h3 className="text-sm font-bold text-text-primary">{t("dialog.rMistakes")}</h3>
            {report.common_mistakes.length === 0 ? (
              <p className="mt-1 text-sm text-text-secondary">{t("dialog.rNoMistakes")}</p>
            ) : (
              <ul className="mt-1 space-y-1 text-sm text-text-secondary" data-testid="report-mistakes">
                {report.common_mistakes.map((m) => (
                  <li key={m.code}>• {(uz ? m.tip_uz : m.tip_de) || m.tip_de || m.code} <span className="text-text-muted">×{m.count}</span></li>
                ))}
              </ul>
            )}
          </div>

          {report.words_learned.length > 0 && (
            <div className={box}>
              <h3 className="text-sm font-bold text-text-primary">{t("dialog.rLearned")}</h3>
              <ul className="mt-2 flex flex-wrap gap-1.5" data-testid="report-words">
                {report.words_learned.map((w) => (
                  <li key={w.de} className="rounded-full bg-accent-blue/10 px-2.5 py-1 text-xs text-text-primary"><span className="font-semibold">{w.de}</span> · {w.uz}</li>
                ))}
              </ul>
            </div>
          )}

          {report.words_to_practise.length > 0 && (
            <div className={box}>
              <h3 className="text-sm font-bold text-text-primary">{t("dialog.rPractise")}</h3>
              <p className="mt-1 text-sm text-text-secondary">{report.words_to_practise.join(", ")}</p>
            </div>
          )}

          <div className={box}>
            <h3 className="text-sm font-bold text-text-primary">{t("dialog.rRecommend")}</h3>
            <ul className="mt-1 space-y-1 text-sm text-text-secondary" data-testid="report-recommendations">
              {(uz ? report.recommendations.uz : report.recommendations.de).map((r) => <li key={r}>• {r}</li>)}
            </ul>
          </div>
        </>
      )}

      <div className="flex flex-wrap justify-center gap-3">
        <button type="button" onClick={onAgain} data-testid="dialog-again" className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90">
          <RotateCcw size={16} aria-hidden="true" /> {t("dialog.again")}
        </button>
        <Link href="/dialog" className="inline-flex min-h-11 items-center rounded-lg bg-surface-card px-4 py-2 text-sm font-semibold text-text-primary ring-1 ring-surface-border hover:bg-surface-hover" data-testid="dialog-other-topics">
          {t("dialog.otherTopics")}
        </Link>
      </div>
    </section>
  );
}
