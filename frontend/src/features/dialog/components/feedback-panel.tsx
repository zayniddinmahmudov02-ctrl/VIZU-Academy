"use client";

import { CheckCircle2, Lightbulb, RefreshCcw } from "lucide-react";

import type { AnswerResult } from "@/features/dialog/lib/types";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const WORD_TONE: Record<string, string> = {
  ok: "bg-success/15 text-success",
  close: "bg-warning/20 text-warning",
  wrong: "bg-danger/15 text-danger",
  missing: "bg-danger/15 text-danger line-through",
  extra: "bg-surface-hover text-text-muted",
};

/** What the server decided about the last answer: the heard text, the word-by-word comparison, the retry counter and the hint. Only server values are shown. */
export default function FeedbackPanel({ result }: { result: AnswerResult }) {
  const { t, language } = useTranslation();
  const uz = language !== "de";
  const f = result.feedback;
  const ok = result.outcome === "ACCEPT";
  const message = (uz ? f.uz : f.de) || (uz ? f.de : f.uz);
  const hint = result.show ? (uz ? result.show.hint_uz : result.show.hint_de) || result.show.hint_de || result.show.hint_uz : null;
  const words = f.words.filter((w) => w.expected || w.heard);

  return (
    <div className={cn("space-y-2 rounded-card p-3 text-sm ring-1", ok ? "bg-success/10 ring-success/30" : "bg-warning/10 ring-warning/30")} role="status" data-testid="dialog-feedback" data-outcome={result.outcome}>
      <p className="flex items-center gap-2 font-semibold text-text-primary">
        {ok ? <CheckCircle2 size={18} className="text-success" aria-hidden="true" /> : <RefreshCcw size={18} className="text-warning" aria-hidden="true" />}
        {message ?? t(ok ? "dialog.stAccepted" : "dialog.stRetry")}
      </p>
      {result.transcript && (
        <p className="text-text-secondary">
          {t("dialog.heard")} <span className="font-medium text-text-primary" data-testid="dialog-transcript">„{result.transcript}“</span>
        </p>
      )}
      {!ok && result.show?.target_de && (
        <p className="text-text-secondary">
          {t("dialog.expected")} <span className="font-semibold text-text-primary" data-testid="dialog-target">{result.show.target_de}</span>
        </p>
      )}
      {words.length > 0 && (
        <ul className="flex flex-wrap gap-1.5" aria-label={t("dialog.wordsTitle")} data-testid="dialog-words">
          {words.map((w, i) => (
            <li key={`${w.expected ?? w.heard}-${i}`} className={cn("rounded-full px-2 py-0.5 text-xs font-medium", WORD_TONE[w.status] ?? WORD_TONE.wrong)} title={t(`dialog.${w.status === "ok" ? "wOk" : w.status === "close" ? "wClose" : w.status === "missing" ? "wMissing" : w.status === "extra" ? "wExtra" : "wWrong"}`)}>
              {w.expected ?? w.heard}
            </li>
          ))}
        </ul>
      )}
      {f.issues.slice(0, 2).map((issue) => {
        const tip = (uz ? issue.tip_uz : issue.tip_de) || issue.tip_de;
        return tip ? (
          <p key={issue.code} className="flex items-start gap-2 text-text-secondary" data-testid="dialog-tip">
            <Lightbulb size={16} className="mt-0.5 shrink-0 text-accent-gold" aria-hidden="true" />
            <span><span className="font-semibold">{t("dialog.soundTip")}:</span> {tip}</span>
          </p>
        ) : null;
      })}
      {hint && <p className="text-text-secondary"><span className="font-semibold">{t("dialog.hint")}:</span> {hint}</p>}
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-text-muted">
        {!ok && result.outcome !== "ASSISTED" && <span data-testid="dialog-attempt">{t("dialog.attempt", { a: Math.min(result.retry.used + 1, result.retry.max), b: result.retry.max })}</span>}
        {f.pronunciation_scored && f.pronunciation !== null && <span>{t("dialog.pronProvider", { n: Math.round(f.pronunciation) })}</span>}
        {f.pronunciation_scored && f.pronunciation === null &&<span>{t("dialog.matchOnly")}</span>}
        {result.input_mode === "text" && <span>{t("dialog.typedNote")}</span>}
      </p>
    </div>
  );
}
