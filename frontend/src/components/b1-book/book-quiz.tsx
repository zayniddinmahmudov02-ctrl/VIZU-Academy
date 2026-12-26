"use client";

import { useRef, useState } from "react";

import type { B1Block, B1QuizItem } from "@/features/b1-book/types";

import { useB1Answers } from "./b1-answers";
import { GermanChars } from "./german-chars";

/** Questions under the book pages of a section whose pages have no task of their own. The answers are cells like the ones on a page: saved
 * as they are chosen, handed in with the section's button and graded on the server. */
export function BookQuiz({ block }: { block: Extract<B1Block, { type: "quiz" }> }) {
  return (
    <div className="scroll-mt-24 space-y-3 rounded-xl border border-[var(--lv)]/30 bg-white p-4 text-[#14203f] shadow-sm" data-testid="b1-quiz">
      <p className="text-base font-extrabold text-[var(--lv)]">{block.title}</p>
      <ol className="space-y-3">
        {block.items.map((item, i) => <QuizItem key={item.id} item={item} number={i + 1} />)}
      </ol>
    </div>
  );
}

function QuizItem({ item, number }: { item: B1QuizItem; number: number }) {
  const { answers, setAnswer, locked, closed } = useB1Answers();
  const isLocked = locked.has(item.id);
  // right / wrong only exists for a handed-in section
  const verdict = Object.values(closed).map((c) => c?.cells?.[item.id]).find((v) => v !== undefined);
  const chosen = answers[item.id] ?? "";
  const look = (value: string) => chosen !== value ? "border-[#d5ddee] bg-white enabled:hover:border-[var(--lv)]"
    : verdict === undefined ? "border-[var(--lv)] bg-[var(--lv)] text-white"
    : verdict ? "border-emerald-700 bg-emerald-600 text-white" : "border-red-700 bg-red-600 text-white";
  const options: [string, string][] = item.type === "tf" ? [["R", "Richtig"], ["F", "Falsch"]]
    : item.type === "choice" ? Object.entries(item.options).map(([k, v]) => [k, `${k}) ${v}`]) : [];

  return (
    <li className="rounded-lg border border-[#e3e8f4] p-3" data-testid="b1-quiz-item" data-cell={item.id} data-result={verdict === undefined ? undefined : verdict ? "correct" : "wrong"}>
      {item.type === "gap" ? <GapLine item={item} number={number} value={chosen} readOnly={isLocked} verdict={verdict} onChange={(v) => setAnswer(item.id, v)} /> : (
        <>
          <p className="text-[15px] font-semibold"><span className="mr-1.5 text-[var(--lv)]">{number}.</span>{item.text}</p>
          <div className={`mt-2 ${item.type === "tf" ? "flex flex-wrap gap-2" : "grid gap-1.5"}`} role="radiogroup" aria-label={item.text}>
            {options.map(([value, label]) => (
              <button key={value} type="button" role="radio" aria-checked={chosen === value} disabled={isLocked} data-testid={item.type === "tf" ? "b1-tf" : "b1-choice"}
                      data-cell={item.id} data-value={value} onClick={() => setAnswer(item.id, chosen === value ? "" : value)}
                      className={`min-h-10 rounded-lg border px-3 py-1.5 text-left text-sm font-semibold ${look(value)}`}>{label}</button>
            ))}
          </div>
        </>
      )}
    </li>
  );
}

function GapLine({ item, number, value, readOnly, verdict, onChange }: {
  item: B1QuizItem; number: number; value: string; readOnly: boolean; verdict: boolean | undefined; onChange: (value: string) => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  const [focused, setFocused] = useState(false);
  const [before, after = ""] = item.text.split("___");
  const tint = verdict === undefined ? "border-[var(--lv)]" : verdict ? "border-emerald-700 bg-emerald-100" : "border-red-700 bg-red-100";
  return (
    <>
      <p className="text-[15px] font-semibold leading-10">
        <span className="mr-1.5 text-[var(--lv)]">{number}.</span>{before}
        <input ref={ref} type="text" value={value} readOnly={readOnly} onChange={(e) => onChange(e.target.value)} onFocus={() => setFocused(true)}
               onBlur={() => setFocused(false)} autoComplete="off" autoCapitalize="off" spellCheck={false} aria-label={`${number}. ${item.text}`}
               data-testid="b1-gap" data-cell={item.id} className={`mx-1 w-32 rounded border-0 border-b-2 px-2 py-0.5 text-center font-bold focus:outline-none focus:ring-2 focus:ring-[var(--lv)] ${tint}`} />
        {after}
      </p>
      {focused && !readOnly && <GermanChars target={ref} value={value} onChange={onChange} className="mt-1 flex-wrap" />}
    </>
  );
}
