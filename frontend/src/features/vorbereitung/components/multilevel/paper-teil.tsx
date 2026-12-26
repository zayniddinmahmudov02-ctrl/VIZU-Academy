"use client";

import { Check } from "lucide-react";

import { resolveMediaUrl } from "@/lib/media";
import { cn } from "@/lib/utils";
import { useTranslation } from "@/lib/i18n/use-translation";

import type { PaperOption, PaperQuestion, PaperTeil } from "../../types/multilevel-exam.types";
import TaskText from "../task-text";

const LETTERS = "ABCDEFGHIJ";
// ORDERING / MATCHING items choose a letter from a list printed in the text (parts A–E, headings A–J)
const LETTER_ONLY = new Set(["ORDERING", "MATCHING"]);
// Goethe A2: an option "img:<path>" is a picture (Hören Teil 2 / Teil 3, Twemoji symbols served from the media folder)
const IMG = "img:";

export function isPictureOption(o: PaperOption): boolean {
  return o.option_text.startsWith(IMG);
}

function pictureSrc(o: PaperOption): string {
  return resolveMediaUrl(o.option_text.slice(IMG.length)) ?? "";
}

interface Props {
  teil: PaperTeil;
  /** exam: answer buttons; preview: read-only with the keys marked (admin). */
  mode: "exam" | "preview";
  answers?: Record<string, string[]>;
  onAnswer?: (question: PaperQuestion, optionIds: string[]) => void;
  disabled?: boolean;
  savingState?: Record<string, "saving" | "saved" | "error">;
  /** "GOETHE_A2" / "GOETHE_B1": the Goethe paper (letters a, b, c · short letter answers as chips; A2 also picture options and the Hören Teil 2 picture list) */
  format?: "GOETHE_A2" | "GOETHE_B1" | null;
  /** Rendered below the prompt of a Schreiben / Sprechen Teil (editor / recorder). */
  children?: React.ReactNode;
}

/** One Teil of a Multilevel exam paper: instructions, text / image / audio, the Schreiben / Sprechen prompt and the
 * questions. Keys exist only in the admin preview payload; the student paper never contains them. */
export default function PaperTeilView({ teil, mode, answers = {}, onAnswer, disabled, savingState = {}, format = null, children }: Props) {
  const { t } = useTranslation();
  const goethe = format === "GOETHE_A2" || format === "GOETHE_B1";
  // Hören Teil 2 (A2): the same nine pictures for every question → the pictures are shown ONCE, each question picks a letter, and a letter can be used once
  const grid = goethe && teil.questions.length > 1 && teil.questions.every((q) => q.options.length > 3 && q.options.every(isPictureOption)) &&
    teil.questions.every((q) => q.options.every((o, i) => o.option_text === teil.questions[0].options[i].option_text));
  const used = (q: PaperQuestion): Set<number> => {
    const taken = new Set<number>();
    for (const other of teil.questions) {
      if (other.id === q.id) continue;
      const i = other.options.findIndex((o) => (answers[other.id] ?? []).includes(o.id));
      if (i >= 0) taken.add(i);
    }
    return taken;
  };
  return (
    <section className="rounded-2xl bg-surface-card p-4 shadow-[var(--shadow-sm)] ring-1 ring-surface-border sm:p-6" data-testid="paper-teil">
      <h2 className="text-lg font-bold text-text-primary">{teil.title}</h2>
      {teil.instructions && <p className="mt-1 whitespace-pre-line text-sm font-medium text-text-secondary">{teil.instructions}</p>}
      {teil.description && <TaskText value={teil.description} className="mt-3 text-sm" />}

      {teil.kind === "listening" &&
        (teil.audio_shared ? (
          <p className="mt-4 text-xs text-text-muted" data-testid="teil-shared-audio-note">{t("multilevelExam.sharedAudioTeil")}</p>
        ) : teil.audio_url ? (
          <audio controls preload="metadata" controlsList="nodownload noplaybackrate" src={teil.audio_url} className="mt-4 w-full">
            <track kind="captions" />
          </audio>
        ) : (
          <p className="mt-4 rounded-xl bg-surface-hover px-4 py-3 text-sm text-text-muted" data-testid="teil-audio-missing">{t("multilevelExam.audioMissing")}</p>
        ))}

      {teil.image_url && (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={resolveMediaUrl(teil.image_url)!} alt="" data-testid="teil-image"
          // picture questions of a Hören Teil (Goethe A1) are a tall page: full width, never squeezed into a fixed height
          className={cn("mt-4 w-full rounded-xl", teil.kind === "listening" ? "mx-auto h-auto max-w-2xl" : "max-h-[460px] object-contain")} />
      )}
      {teil.text && <TaskText value={teil.text} className="mt-4 text-[15px] leading-relaxed" />}

      {grid && (
        <ul className="mt-4 grid grid-cols-3 gap-2 sm:grid-cols-5 lg:grid-cols-9" data-testid="picture-grid">
          {teil.questions[0].options.map((o, i) => (
            <li key={o.id} className="flex flex-col items-center gap-1 rounded-xl bg-surface-hover/50 p-2 ring-1 ring-surface-border">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={pictureSrc(o)} alt="" className="h-12 w-12 sm:h-14 sm:w-14" loading="lazy" />
              <span className="text-sm font-bold text-text-primary">{(LETTERS[i] ?? String(i + 1)).toLowerCase()}</span>
            </li>
          ))}
        </ul>
      )}

      {teil.writing_task && (
        <div className="mt-4 space-y-3">
          <TaskText value={teil.writing_task.task_text} />
          {teil.writing_task.image_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={resolveMediaUrl(teil.writing_task.image_url)!} alt="" className="max-h-[420px] w-full rounded-xl object-contain" />
          )}
          {mode === "preview" && teil.writing_task.evaluation_rubric && (
            <p className="whitespace-pre-line rounded-xl bg-surface-hover p-3 text-xs text-text-muted">{teil.writing_task.evaluation_rubric}</p>
          )}
        </div>
      )}
      {teil.speaking_task && (
        <div className="mt-4 space-y-3">
          <TaskText value={teil.speaking_task.task_text} />
          {teil.speaking_task.image_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={resolveMediaUrl(teil.speaking_task.image_url)!} alt="" className="max-h-[460px] w-full rounded-xl object-contain" />
          )}
        </div>
      )}
      {children}

      {teil.questions.length > 0 && (
        <ol className="mt-5 space-y-3">
          {teil.questions.map((q) => (
            <QuestionItem
              key={q.id}
              question={q}
              mode={mode}
              selected={answers[q.id] ?? []}
              disabled={disabled}
              state={savingState[q.id]}
              goethe={goethe}
              grid={grid}
              takenIndexes={grid ? used(q) : undefined}
              onSelect={(ids) => onAnswer?.(q, ids)}
            />
          ))}
        </ol>
      )}
    </section>
  );
}

function QuestionItem({
  question,
  mode,
  selected,
  disabled,
  state,
  goethe,
  grid,
  takenIndexes,
  onSelect,
}: {
  question: PaperQuestion;
  mode: "exam" | "preview";
  selected: string[];
  disabled?: boolean;
  state?: "saving" | "saved" | "error";
  goethe: boolean;
  grid: boolean;
  /** option positions another question of the Teil already uses (every letter only once) */
  takenIndexes?: Set<number>;
  onSelect: (ids: string[]) => void;
}) {
  const { t } = useTranslation();
  const pictures = goethe && !grid && question.options.length > 0 && question.options.every(isPictureOption);
  // Goethe: short options (the advert letters of the matching Teil) and the picture letters are chips; Ja / Nein, Richtig / Falsch are plain buttons
  const chips = LETTER_ONLY.has(question.question_type) || grid || (goethe && !pictures && question.options.every((o) => o.option_text.length <= 2));
  const plainAnswers = goethe && question.question_type === "TRUE_FALSE";
  const multi = question.question_type === "MULTIPLE_CHOICE";
  const toggle = (id: string) => {
    if (mode !== "exam" || disabled) return;
    if (multi) onSelect(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
    else onSelect(selected.includes(id) ? [] : [id]);
  };
  const letterOf = (i: number) => {
    const base = LETTERS[i] ?? String(i + 1);
    return goethe ? base.toLowerCase() : base;
  };
  return (
    <li className="rounded-xl bg-surface-hover/50 p-3 ring-1 ring-surface-border sm:p-4" data-testid="exam-question">
      <div className="flex items-start justify-between gap-3">
        <p className="whitespace-pre-line break-words text-sm font-medium text-text-primary">{question.question_text}</p>
        {state && (
          <span className={cn("shrink-0 text-[11px] font-semibold", state === "error" ? "text-danger" : "text-text-muted")}>
            {state === "saving" ? t("multilevelExam.saving") : state === "saved" ? t("multilevelExam.saved") : t("multilevelExam.saveError")}
          </span>
        )}
      </div>
      <div className={cn("mt-2", chips ? "flex flex-wrap gap-1.5" : pictures ? "grid grid-cols-3 gap-2" : plainAnswers ? "flex flex-wrap gap-2" : "space-y-1.5")}>
        {question.options.map((o, i) => {
          const isSelected = selected.includes(o.id);
          const isKey = mode === "preview" && o.is_correct;
          const letter = letterOf(i);
          const taken = !isSelected && !!takenIndexes?.has(i);
          return (
            <button
              key={o.id}
              type="button"
              onClick={() => toggle(o.id)}
              disabled={(mode === "exam" && disabled) || taken}
              aria-pressed={isSelected}
              aria-label={pictures ? letter : undefined}
              data-testid="exam-option"
              data-letter={goethe ? letter : undefined}
              className={cn(
                "flex items-center gap-2 rounded-lg text-left text-sm ring-1 transition-colors",
                chips ? "h-9 min-w-9 justify-center px-2 font-bold" : pictures ? "flex-col justify-center gap-1 px-2 py-2" : plainAnswers ? "min-w-24 justify-center px-4 py-2 font-semibold" : "w-full px-3 py-2",
                isSelected
                  ? "bg-accent-blue text-white ring-accent-blue"
                  : isKey
                    ? "bg-success/15 text-text-primary ring-success"
                    : "bg-surface-card text-text-secondary ring-surface-border hover:bg-surface-hover",
                taken && "cursor-not-allowed opacity-40 hover:bg-surface-card",
                mode === "preview" && "cursor-default",
              )}
            >
              {pictures ? (
                <>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={pictureSrc(o)} alt="" className="h-12 w-12 sm:h-14 sm:w-14" loading="lazy" />
                  <span className={cn("font-bold", isSelected ? "text-white" : "text-text-muted")}>{letter}</span>
                </>
              ) : chips ? (
                grid || LETTER_ONLY.has(question.question_type) ? letter : o.option_text
              ) : plainAnswers ? (
                o.option_text
              ) : (
                <>
                  <span className={cn("w-5 shrink-0 font-bold", isSelected ? "text-white" : "text-text-muted")}>{letter}</span>
                  <span className="break-words">{o.option_text}</span>
                </>
              )}
              {isKey && <Check size={14} className="shrink-0 text-success" />}
            </button>
          );
        })}
      </div>
    </li>
  );
}
