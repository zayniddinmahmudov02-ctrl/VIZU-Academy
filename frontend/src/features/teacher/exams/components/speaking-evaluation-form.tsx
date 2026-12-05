"use client";

import { useState } from "react";
import { CheckCircle2, Loader2 } from "lucide-react";

import { fieldClass, Panel } from "@/components/teacher/teacher-ui";
import { getErrorMessage } from "@/features/auth/utils/get-error-message";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { useEvaluateSpeaking } from "../hooks";
import { convertedFor, evaluationBody, formatPoints, initialPoints, parseServerError, pointsProblem, speakingRaw, SPEAKING_RAW_MAX, SPEAKING_SCHEME, SPEAKING_TEILE } from "../lib";
import type { PointsProblem } from "../lib";
import type { SpeakingSection } from "../types";

const PROBLEM_KEY: Record<PointsProblem, string> = {
  EMPTY: "texam.inputEmpty", INVALID: "texam.inputInvalid", NEGATIVE: "texam.inputNegative", ABOVE_MAX: "texam.inputAbove", STEP: "texam.inputStep",
};

/** The server answer as a sentence in the user's language: "TEIL_ABOVE_MAX:1.1 …" → texam.err_TEIL_ABOVE_MAX, anything unknown → a general text. */
function serverErrorText(t: (key: string, vars?: Record<string, string | number>) => string, message: string): string {
  const parsed = parseServerError(message);
  if (parsed) {
    const key = `texam.err_${parsed.code}`;
    const text = t(key, { teil: parsed.teil ?? "" });
    if (text !== key) return text;
  }
  return t("texam.saveFailed");
}

/** Sprechen scored Teil by Teil (1.1 / 1.2 / 2 / 3 = 5 / 5 / 5 / 6, steps of 0.5). The total and the 0–75 result shown here are a preview with the
 *  official table; the server validates every value again and computes the stored result itself. */
export default function SpeakingEvaluationForm({ attemptId, section }: { attemptId: string; section: SpeakingSection }) {
  const { t, language } = useTranslation();
  const evaluate = useEvaluateSpeaking(attemptId);
  const mine = section.scheme === SPEAKING_SCHEME && section.source === "MANUAL"; // only a person's own texts are offered for editing — never the AI's
  const [inputs, setInputs] = useState(() => initialPoints(section.teile, section.scheme));
  const [notes, setNotes] = useState<Record<string, string>>(() => Object.fromEntries(section.teile.filter((x) => mine && x.feedback).map((x) => [x.key, x.feedback as string])));
  const [feedback, setFeedback] = useState(() => (mine ? section.feedback ?? "" : ""));
  const [touched, setTouched] = useState(false);
  const [saved, setSaved] = useState(false);

  const raw = speakingRaw(inputs);
  const converted = convertedFor(raw, section.conversion_table);
  const editing = section.scheme === SPEAKING_SCHEME;

  function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched(true);
    setSaved(false);
    if (raw === null) return;
    evaluate.mutate(evaluationBody(inputs, feedback, notes), { onSuccess: () => setSaved(true) });
  }

  return (
    <Panel title={editing ? t("texam.evalTitleUpdate") : t("texam.evalTitle")} className="ring-2 ring-accent-blue/20" testId="speaking-evaluation-form">
      <form onSubmit={submit} noValidate className="space-y-4">
        <p className="text-xs text-text-secondary">{t("texam.evalHint")}</p>

        <div className="space-y-3">
          {SPEAKING_TEILE.map(({ key, max }) => {
            const text = inputs[key] ?? "";
            const problem = touched || text !== "" ? pointsProblem(text, max) : null;
            return (
              <div key={key} className="grid gap-2 sm:grid-cols-[9rem_7rem_1fr] sm:items-start" data-testid={`teil-row-${key}`}>
                <div>
                  <p className="text-sm font-semibold text-text-primary">{t("texam.teilLabel", { teil: key })}</p>
                  <p className="text-xs text-text-muted">{t("texam.teilMax", { max: formatPoints(max, language) })}</p>
                </div>
                <div>
                  <input
                    value={text}
                    onChange={(e) => { setInputs({ ...inputs, [key]: e.target.value }); setSaved(false); }}
                    inputMode="decimal"
                    autoComplete="off"
                    aria-label={`${t("texam.teilLabel", { teil: key })} (${t("texam.teilMax", { max: formatPoints(max, language) })})`}
                    aria-invalid={problem !== null}
                    className={cn(fieldClass, "w-full tabular-nums", problem && "border-danger")}
                    data-testid={`teil-points-${key}`}
                  />
                  {problem && <p role="alert" className="mt-1 text-xs text-danger">{t(PROBLEM_KEY[problem], { max: formatPoints(max, language) })}</p>}
                </div>
                <input
                  value={notes[key] ?? ""}
                  onChange={(e) => setNotes({ ...notes, [key]: e.target.value })}
                  maxLength={1000}
                  placeholder={t("texam.teilNote", { teil: key })}
                  aria-label={t("texam.teilNote", { teil: key })}
                  className={`${fieldClass} w-full`}
                  data-testid={`teil-note-${key}`}
                />
              </div>
            );
          })}
        </div>

        <div className="grid gap-3 sm:grid-cols-2" aria-live="polite">
          <div className="rounded-xl bg-surface-hover/60 p-3 text-center">
            <p className="text-xs text-text-muted">{t("texam.rawTotal")}</p>
            <p className="text-xl font-bold text-text-primary" data-testid="raw-total">{raw === null ? "—" : formatPoints(raw, language)} <span className="text-sm font-medium text-text-muted">/ {SPEAKING_RAW_MAX}</span></p>
          </div>
          <div className="rounded-xl bg-accent-blue/5 p-3 text-center">
            <p className="text-xs text-text-muted">{t("texam.converted")}</p>
            <p className="text-xl font-bold text-text-primary" data-testid="converted-total">{converted === null ? "—" : converted} <span className="text-sm font-medium text-text-muted">/ 75</span></p>
            <p className="text-[11px] text-text-muted">{t("texam.convertedHint")}</p>
          </div>
        </div>

        <label className="block">
          <span className="mb-1 block text-xs font-medium text-text-secondary">{t("texam.overallFeedback")}</span>
          <textarea value={feedback} onChange={(e) => setFeedback(e.target.value)} rows={4} maxLength={4000} className={`${fieldClass} w-full`} data-testid="speaking-feedback" />
        </label>

        {touched && raw === null && <p role="alert" className="text-xs text-danger">{t("texam.fillAll")}</p>}
        {evaluate.isError && <p role="alert" className="text-sm text-danger" data-testid="evaluation-error">{serverErrorText(t, getErrorMessage(evaluate.error, ""))}</p>}
        {saved && !evaluate.isPending && <p role="status" className="flex items-center gap-1.5 text-sm text-success" data-testid="evaluation-saved"><CheckCircle2 size={16} /> {t("texam.saved")}</p>}

        <button
          type="submit"
          disabled={evaluate.isPending || raw === null}
          className="inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-accent-blue px-5 py-2 text-sm font-semibold text-white disabled:opacity-50"
          data-testid="speaking-save"
        >
          {evaluate.isPending ? <Loader2 size={16} className="animate-spin" /> : <CheckCircle2 size={16} />}
          {evaluate.isPending ? t("texam.saving") : t("texam.save")}
        </button>
      </form>
    </Panel>
  );
}
