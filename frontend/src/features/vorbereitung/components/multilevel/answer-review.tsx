"use client";

import { Check, Minus, X } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

import { SECTION_LABEL_KEY } from "../../lib/multilevel-labels";
import type { ResultSection } from "../../types/multilevel-exam.types";

/** The Lesen / Hören answers of a finished attempt: chosen and correct option per question (the server sends keys only after the exam).
 * `goethe`: Goethe A2 / B1 — letters a, b, c (none for Ja / Nein, Richtig / Falsch and the advert letters), picture options shown as their letter, and
 * (A2) the transcript of each question of the finished Hören. */
export default function AnswerReview({ section, goethe = false }: { section: ResultSection; goethe?: boolean }) {
  const { t } = useTranslation();
  return (
    <details className="rounded-2xl bg-surface-card p-4 ring-1 ring-surface-border sm:p-5">
      <summary className="cursor-pointer text-sm font-semibold text-text-primary">{t("multilevelExam.review")} — {t(SECTION_LABEL_KEY[section.type])}</summary>
      <ol className="mt-3 space-y-2">
        {section.review!.map((r) => {
          const text = (ids: string[]) => ids.map((id) => {
            const i = r.options.findIndex((o) => o.id === id);
            if (i < 0) return "";
            const letter = goethe ? "abcdefghij"[i] : "ABCDEFGHIJ"[i];
            if (r.options[i].option_text.startsWith("img:")) return letter ?? String(i + 1);
            const plain = goethe && (r.options.length === 2 || r.options.every((o) => o.option_text.length <= 2));
            return plain ? r.options[i].option_text : `${letter ?? i + 1}) ${r.options[i].option_text}`;
          }).join(", ");
          return (
            <li key={r.question_id} className="rounded-xl bg-surface-hover/50 p-3 text-sm" data-testid="review-item" data-has-key={r.has_key === false ? "0" : "1"}>
              <p className="flex items-start gap-2 font-medium text-text-primary">
                {r.has_key === false ? <Minus size={15} className="mt-0.5 shrink-0 text-text-muted" />
                  : r.is_correct ? <Check size={15} className="mt-0.5 shrink-0 text-success" /> : <X size={15} className="mt-0.5 shrink-0 text-danger" />}
                <span className="line-clamp-3 break-words">{r.question_text}</span>
              </p>
              <p className="mt-1 text-xs text-text-secondary">{t("multilevelExam.yourAnswer")}: {r.chosen.length ? text(r.chosen) : t("multilevelExam.noAnswer")}</p>
              {r.has_key === false ? <p className="text-xs text-text-muted">{t("multilevelExam.noKeyQuestion")}</p>
                : !r.is_correct && <p className="text-xs text-success">{t("multilevelExam.correctAnswer")}: {text(r.correct)}</p>}
              {goethe && r.explanation && (
                <details className="mt-1.5 text-xs text-text-secondary" data-testid="review-transcript">
                  <summary className="cursor-pointer font-semibold text-accent-blue">{t("goetheA2.transcript")}</summary>
                  <p className="mt-1 whitespace-pre-line break-words">{r.explanation}</p>
                </details>
              )}
            </li>
          );
        })}
      </ol>
    </details>
  );
}
