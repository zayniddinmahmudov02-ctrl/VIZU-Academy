"use client";

import { useRef, useState } from "react";

import type { B1Cell, B1Rect } from "@/features/b1-book/types";

import { useB1Answers } from "./b1-answers";
import { GermanChars } from "./german-chars";

/** Cells sit ON the book page: px of the page image -> % of the page box. The font size follows the page width (container query units). */
export function rectStyle(r: B1Rect, size: { w: number; h: number }) {
  return { left: `${(r.x / size.w) * 100}%`, top: `${(r.y / size.h) * 100}%`, width: `${(r.w / size.w) * 100}%`, height: `${(r.h / size.h) * 100}%` };
}

export function PageCell({ cell, size }: { cell: B1Cell; size: { w: number; h: number } }) {
  const { answers, setAnswer, check, locked, closed } = useB1Answers();
  const isLocked = locked.has(cell.id);
  // right / wrong only exists for a handed-in section whose key the owner confirmed
  const verdict = Object.values(closed).map((c) => c?.cells?.[cell.id]).find((v) => v !== undefined);
  const fieldTint = verdict === undefined ? "" : verdict ? "bg-emerald-100 ring-2 ring-emerald-600" : "bg-red-100 ring-2 ring-red-600";
  const outline = check ? "outline outline-1 outline-red-500/80" : "";
  if (cell.type === "tf" || cell.type === "choice") {
    const opts = cell.options as Record<string, B1Rect>;
    return (
      <>
        {Object.keys(opts).map((v) => {
          const on = answers[cell.id] === v;
          // the printed option disappears under a white box that carries its word again; the chosen one is blue (green / red once graded)
          const look = !on ? "border-blue-600 bg-white text-[#14203f] enabled:hover:bg-blue-50"
            : verdict === undefined ? "border-blue-700 bg-blue-600 text-white"
            : verdict ? "border-emerald-700 bg-emerald-600 text-white" : "border-red-700 bg-red-600 text-white";
          return (
            <button key={v} type="button" role="radio" aria-checked={on} aria-label={`${cell.id} ${v === "R" ? "richtig" : v === "F" ? "falsch" : v}`}
                    data-testid={cell.type === "tf" ? "b1-tf" : "b1-choice"} data-cell={cell.id} data-value={v} disabled={isLocked} onClick={() => setAnswer(cell.id, on ? "" : v)}
                    className={`absolute grid place-items-center overflow-hidden rounded-[0.35cqw] border p-0 font-bold leading-none ${look} ${outline}`}
                    style={{ ...rectStyle(opts[v], size), fontSize: `${Math.min(1.45, (opts[v].h / size.w) * 68)}cqw` }}>
              {cell.labels?.[v] ?? ""}
            </button>
          );
        })}
      </>
    );
  }
  return <TextCell cell={cell} size={size} readOnly={isLocked} className={`${outline} ${fieldTint}`} />;
}

/** A gap / free line of the page. While it is being typed in, the umlaut buttons stand just above it. */
function TextCell({ cell, size, readOnly, className }: { cell: Extract<B1Cell, { type: "text" | "gap" }>; size: { w: number; h: number }; readOnly: boolean; className: string }) {
  const { answers, setAnswer } = useB1Answers();
  const ref = useRef<HTMLInputElement>(null);
  const [focused, setFocused] = useState(false);
  const value = answers[cell.id] ?? "";
  const r = cell.rect;
  const below = r.y < size.h * 0.12;
  const fromRight = r.x > size.w * 0.45;
  return (
    <>
      <input ref={ref} type="text" value={value} onChange={(e) => setAnswer(cell.id, e.target.value)} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
             autoComplete="off" autoCapitalize="off" spellCheck={false} readOnly={readOnly} aria-label={cell.id} placeholder={cell.hint} data-testid={cell.type === "gap" ? "b1-gap" : "b1-text"} data-cell={cell.id}
             className={`absolute rounded-[3px] border-0 border-b-2 border-blue-600/70 bg-white px-[0.3em] font-semibold text-[#14203f] placeholder:text-[1.45cqw] focus:outline-none focus:ring-2 focus:ring-blue-600 ${className}`}
             style={{ ...rectStyle(r, size), fontSize: "1.45cqw" }} />
      {focused && !readOnly && (
        <GermanChars target={ref} value={value} onChange={(next) => setAnswer(cell.id, next)} className="absolute z-20 w-max rounded-lg bg-white p-1 shadow-lg ring-1 ring-blue-600/40"
                     style={{ ...(fromRight ? { right: `${((size.w - r.x - r.w) / size.w) * 100}%` } : { left: `${(r.x / size.w) * 100}%` }),
                              ...(below ? { top: `${((r.y + r.h) / size.h) * 100}%` } : { bottom: `${((size.h - r.y) / size.h) * 100}%` }) }} />
      )}
    </>
  );
}
