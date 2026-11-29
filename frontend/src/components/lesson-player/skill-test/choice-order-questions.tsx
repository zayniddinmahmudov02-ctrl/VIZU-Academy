"use client";

import { useState, type DragEvent } from "react";
import { Check, RotateCcw, X } from "lucide-react";

import { placeTile, sentenceOf, usedTiles } from "@/features/lessons/utils/word-order";
import type { AnswerValue, PublicQuestion, QuestionResult } from "@/features/lessons/services/lesson-skills-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

interface Props {
  question: PublicQuestion;
  value: AnswerValue | undefined;
  result?: QuestionResult;
  disabled: boolean;
  onChange: (value: AnswerValue) => void;
}

/** MULTI_SELECT: every correct option has to be ticked. The key is only known after submission (`result`). */
export function MultiSelectQuestion({ question, value, result, disabled, onChange }: Props) {
  const { t } = useTranslation();
  const ticked = value && typeof value === "object" ? value : {};
  const key = result?.correct_answer && typeof result.correct_answer === "object" ? result.correct_answer : null;

  return (
    <fieldset className="mt-3 space-y-2" data-testid="test-multi">
      <legend className="mb-1 text-xs text-text-muted">{t("lessons.testMultiHint")}</legend>
      {(question.config?.options ?? []).map((option) => {
        const on = !!ticked[option.id];
        const ok = result?.details ? result.details[option.id] : undefined;
        return (
          <label key={option.id}
            className={cn("flex min-h-[44px] cursor-pointer items-center gap-3 rounded-xl px-3 py-2 text-sm ring-1 ring-surface-border transition",
              on && !result && "bg-accent-blue/10 ring-accent-blue", result && (ok ? on && "bg-success/10 ring-success/50" : "bg-danger/10 ring-danger/40"),
              disabled && "cursor-default")}>
            <input type="checkbox" className="size-[18px] shrink-0 accent-[var(--accent-blue)]" checked={on} disabled={disabled}
              onChange={(e) => {
                const next = { ...ticked };
                if (e.target.checked) next[option.id] = "1";
                else delete next[option.id];
                onChange(next);
              }} data-testid="test-multi-option" />
            <span className="min-w-0 flex-1 text-text-primary">{option.text}</span>
            {key?.[option.id] && <Check size={16} className="shrink-0 text-success" aria-label={t("lessons.testCorrectAnswer")} />}
            {result && on && !key?.[option.id] && <X size={16} className="shrink-0 text-danger" aria-hidden />}
          </label>
        );
      })}
    </fieldset>
  );
}

const tile = "inline-flex min-h-[44px] select-none items-center rounded-xl px-3 text-sm font-medium ring-1 transition motion-safe:active:scale-[0.97]";

/** WORD_ORDER (Satzbildung): tap a word to add it to the sentence, tap it there to take it back; with a mouse the words can also be
 * dragged into place. */
export function WordOrderQuestion({ question, value, result, disabled, onChange }: Props) {
  const { t } = useTranslation();
  const tiles = question.config?.tokens ?? [];
  const sentence = typeof value === "string" ? value : "";
  const used = usedTiles(sentence, tiles);
  const [dragged, setDragged] = useState<string | null>(null);
  const set = (ids: string[]) => onChange(sentenceOf(ids, tiles));
  const ok = result ? result.is_correct : undefined;

  function drop(e: DragEvent, index: number) {
    e.preventDefault();
    e.stopPropagation();
    if (dragged && !disabled) set(placeTile(used, dragged, index));
    setDragged(null);
  }
  const drag = (id: string) => ({
    draggable: !disabled,
    onDragStart: (e: DragEvent) => { setDragged(id); e.dataTransfer.setData("text/plain", id); },
    onDragEnd: () => setDragged(null),
  });

  return (
    <div className="mt-3 space-y-3" data-testid="test-word-order">
      <p className="text-xs text-text-muted">{t("lessons.testWordOrderHint")}</p>
      <div role="group" aria-label={t("lessons.testWordOrderSentence")} data-testid="word-order-sentence"
        onDragOver={(e) => e.preventDefault()} onDrop={(e) => drop(e, used.length)}
        className={cn("flex min-h-[60px] flex-wrap items-center gap-2 rounded-xl border-2 border-dashed border-surface-border p-2",
          ok === true && "border-success/60 bg-success/10", ok === false && "border-danger/50 bg-danger/10")}>
        {used.map((id, index) => (
          <button key={id} type="button" disabled={disabled} {...drag(id)} onDragOver={(e) => e.preventDefault()} onDrop={(e) => drop(e, index)}
            onClick={() => set(used.filter((x) => x !== id))} data-testid="word-order-used"
            className={cn(tile, "bg-accent-blue/10 text-text-primary ring-accent-blue/50")}>
            {tiles.find((x) => x.id === id)?.text}
          </button>
        ))}
      </div>
      {!disabled && (
        <div className="flex flex-wrap items-center gap-2">
          {tiles.filter((x) => !used.includes(x.id)).map((x) => (
            <button key={x.id} type="button" {...drag(x.id)} onClick={() => set([...used, x.id])} data-testid="word-order-tile"
              className={cn(tile, "bg-surface-card text-text-primary shadow-sm ring-surface-border hover:bg-surface-hover")}>
              {x.text}
            </button>
          ))}
          {used.length > 0 && (
            <button type="button" onClick={() => set([])} className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-3 text-xs font-semibold text-accent-blue hover:bg-surface-hover">
              <RotateCcw size={14} aria-hidden /> {t("lessons.testWordOrderReset")}
            </button>
          )}
        </div>
      )}
      {ok === false && typeof result?.correct_answer === "string" && (
        <p className="text-xs text-success">{t("lessons.testCorrectAnswer")}: {result.correct_answer}</p>
      )}
    </div>
  );
}
