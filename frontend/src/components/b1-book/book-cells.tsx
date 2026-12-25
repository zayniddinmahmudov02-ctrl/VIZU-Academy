"use client";

import { Check } from "lucide-react";

import type { B1Cell, B1Rect } from "@/features/b1-book/types";

import { useB1Answers } from "./b1-answers";

/** Cells sit ON the book page: px of the page image -> % of the page box. The font size follows the page width (container query units). */
export function rectStyle(r: B1Rect, size: { w: number; h: number }) {
  return { left: `${(r.x / size.w) * 100}%`, top: `${(r.y / size.h) * 100}%`, width: `${(r.w / size.w) * 100}%`, height: `${(r.h / size.h) * 100}%` };
}

export function PageCell({ cell, size }: { cell: B1Cell; size: { w: number; h: number } }) {
  const { answers, setAnswer, check, locked, closed } = useB1Answers();
  const isLocked = locked.has(cell.id);
  // right / wrong only exists for a handed-in section whose key the owner confirmed
  const verdict = Object.values(closed).map((c) => c?.cells?.[cell.id]).find((v) => v !== undefined);
  const tint = verdict === undefined ? "" : verdict ? "bg-emerald-500/25 ring-2 ring-emerald-600" : "bg-red-500/20 ring-2 ring-red-600";
  const outline = check ? "outline outline-1 outline-red-500/80" : "";
  if (cell.type === "tf" || cell.type === "choice") {
    const opts = cell.options as Record<string, B1Rect>;
    return (
      <>
        {Object.keys(opts).map((v) => {
          const on = answers[cell.id] === v;
          return (
            <button key={v} type="button" role="radio" aria-checked={on} aria-label={`${cell.id} ${v === "R" ? "richtig" : v === "F" ? "falsch" : v}`}
                    data-testid={cell.type === "tf" ? "b1-tf" : "b1-choice"} data-cell={cell.id} data-value={v} disabled={isLocked} onClick={() => setAnswer(cell.id, on ? "" : v)}
                    className={`absolute grid place-items-center rounded-[3px] border-0 p-0 ${outline} ${on ? `bg-[var(--lv)]/20 ${tint}` : "bg-transparent hover:bg-[var(--lv)]/10"}`}
                    style={rectStyle(opts[v], size)}>
              {on && <Check className="h-[80%] w-[80%] text-[var(--lv)]" strokeWidth={4} aria-hidden />}
            </button>
          );
        })}
      </>
    );
  }
  return (
    <input type="text" value={answers[cell.id] ?? ""} onChange={(e) => setAnswer(cell.id, e.target.value)} autoComplete="off" autoCapitalize="off" spellCheck={false} readOnly={isLocked}
           aria-label={cell.id} data-testid={cell.type === "gap" ? "b1-gap" : "b1-text"} data-cell={cell.id}
           className={`absolute rounded-[3px] border-0 border-b-2 border-dotted border-[var(--lv)]/60 bg-[var(--lv)]/5 px-[0.3em] font-semibold text-[#14203f] focus:outline-none focus:border-solid focus:bg-white ${outline} ${tint}`}
           style={{ ...rectStyle(cell.rect, size), fontSize: "1.45cqw" }} />
  );
}
