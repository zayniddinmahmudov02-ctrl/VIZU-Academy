"use client";

import { formatDateTime } from "@/features/activity/lib/format";
import type { AiEvaluationView, AiTeil } from "@/features/vorbereitung/types/multilevel-exam.types";
import { useTranslation } from "@/lib/i18n/use-translation";

/** The evaluation of a Schreiben / Sprechen section (raw → converted, per Teil score, criteria, transcript, mistakes, strengths,
 *  recommendations) — the same view for the student's result page and the teacher's group drill-down. Server data only. A Sprechen result a
 *  teacher or administrator scored Teil by Teil (score_source MANUAL) names its evaluator and date instead of "KI". */
export default function AiEvaluationDetails({ evaluation, open = true }: { evaluation: AiEvaluationView; open?: boolean }) {
  const { t, language } = useTranslation();
  const person = evaluation.score_source === "MANUAL" && !!evaluation.evaluator;
  return (
    <details className="mt-3 rounded-xl bg-surface-hover/50 p-3 ring-1 ring-surface-border" open={open} data-testid="ai-evaluation">
      <summary className="cursor-pointer text-sm font-semibold text-text-primary">{person ? t("multilevelExam.personEvaluation") : t("multilevelExam.aiEvaluation")}</summary>
      <div className="mt-3 space-y-4 text-sm">
        {person && (
          <p className="text-xs font-medium text-text-secondary" data-testid="evaluation-evaluator">
            {t("multilevelExam.evaluatedBy", { name: evaluation.evaluator?.name ?? "—" })}
            {evaluation.evaluated_at ? ` · ${formatDateTime(evaluation.evaluated_at, language)}` : ""}
          </p>
        )}
        {evaluation.superseded && <p className="rounded-lg bg-warning/10 p-2 text-xs text-text-secondary" data-testid="evaluation-superseded">{t("multilevelExam.supersededNote")}</p>}
        <p className="text-xs text-text-secondary" data-testid="ai-evaluation-scores">
          {t("multilevelExam.rawScore")}: {evaluation.raw} / {evaluation.raw_max}
          {" · "}{t("multilevelExam.convertedScore")}: {evaluation.converted ?? "—"} / {evaluation.max_converted_score ?? evaluation.max_converted ?? 75}
        </p>
        {evaluation.conversion_missing && <p className="rounded-lg bg-warning/10 p-2 text-xs text-text-secondary">{t("multilevelExam.conversionMissing")}</p>}
        {evaluation.needs_admin && <p className="rounded-lg bg-warning/10 p-2 text-xs text-text-secondary" data-testid="ai-needs-admin">{t("multilevelExam.aiReviewNeeded")}</p>}
        {evaluation.summary && <p className="whitespace-pre-line text-text-secondary">{evaluation.summary}</p>}
        {evaluation.teile.map((teil) => <AiTeilDetails key={`${teil.teil}-${teil.title}`} teil={teil} />)}
        <EvaluationList label={t("multilevelExam.strengths")} items={evaluation.strengths} />
        <EvaluationList label={t("multilevelExam.mistakes")} items={evaluation.mistakes} />
        <EvaluationList label={t("multilevelExam.recommendations")} items={evaluation.recommendations} />
        <EvaluationList label={t("multilevelExam.limitations")} items={evaluation.limitations} />
      </div>
    </details>
  );
}

function AiTeilDetails({ teil }: { teil: AiTeil }) {
  const { t } = useTranslation();
  return (
    <section className="space-y-2 border-t border-surface-border pt-3" data-testid="ai-teil">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-semibold text-text-primary">{teil.title || teil.teil}</h3>
        <span className="font-bold text-text-primary">{teil.score} / {teil.max}</span>
      </div>
      {teil.explanation && <p className="whitespace-pre-line text-text-secondary">{teil.explanation}</p>}
      {!!teil.criteria?.length && (
        <ul className="space-y-1.5">
          {teil.criteria.map((criterion, index) => (
            <li key={`${criterion.key ?? criterion.name}-${index}`} className="rounded-lg bg-surface-card p-2">
              <p className="flex flex-wrap justify-between gap-2 font-medium text-text-primary">
                <span>{criterion.name}</span>
                {criterion.status === "not_assessed" ? <span>{t("multilevelExam.notAssessed")}</span>
                  : criterion.score != null ? <span>{criterion.score} / {criterion.max ?? 5}</span> : null}
              </p>
              {criterion.comment && <p className="mt-1 text-xs text-text-secondary">{criterion.comment}</p>}
            </li>
          ))}
        </ul>
      )}
      {teil.transcript && <details className="text-xs"><summary className="cursor-pointer font-medium text-text-secondary">{t("multilevelExam.transcript")}</summary>
        <p className="mt-1 whitespace-pre-wrap text-text-secondary">{teil.transcript}</p></details>}
      <EvaluationList label={t("multilevelExam.strengths")} items={teil.strengths} />
      {teil.mistakes?.length ? (
        <div>
          <p className="text-xs font-semibold text-text-secondary">{t("multilevelExam.mistakes")}</p>
          <ul className="mt-1 space-y-1">
            {teil.mistakes.map((mistake, index) => (
              <li key={`${mistake.original}-${index}`} className="text-xs text-text-secondary">
                <p><span className="text-danger">{mistake.original}</span> → <span className="text-success">{mistake.correction}</span></p>
                {mistake.explanation && <p>{mistake.explanation}</p>}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      <EvaluationList label={t("multilevelExam.recommendations")} items={teil.recommendations} />
    </section>
  );
}

function EvaluationList({ label, items }: { label: string; items?: string[] }) {
  if (!items?.length) return null;
  return <div><p className="text-xs font-semibold text-text-secondary">{label}</p><ul className="mt-1 list-inside list-disc space-y-1 text-xs text-text-secondary">
    {items.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}
  </ul></div>;
}
