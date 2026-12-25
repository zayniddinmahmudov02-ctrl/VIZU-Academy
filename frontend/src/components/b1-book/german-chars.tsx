"use client";

import type { CSSProperties, RefObject } from "react";
import { flushSync } from "react-dom";

const CHARS = ["ä", "ö", "ü", "ß", "Ä", "Ö", "Ü", "ẞ"] as const;

/** Umlaut / Eszett buttons of one field: the character goes in at the cursor and the field keeps the focus (and the phone keyboard). */
export function GermanChars({ target, value, onChange, maxLength, className = "", style }: {
  target: RefObject<HTMLInputElement | HTMLTextAreaElement | null>; value: string; onChange: (next: string) => void;
  maxLength?: number; className?: string; style?: CSSProperties;
}) {
  function insert(char: string) {
    const el = target.current;
    const start = el?.selectionStart ?? value.length;
    const end = el?.selectionEnd ?? value.length;
    const next = value.slice(0, start) + char + value.slice(end);
    if (maxLength && next.length > maxLength) return;
    flushSync(() => onChange(next));
    el?.focus();
    el?.setSelectionRange(start + 1, start + 1);
  }
  return (
    <div className={`flex gap-1 ${className}`} style={style} role="group" aria-label="ä ö ü ß" data-testid="b1-chars">
      {CHARS.map((c) => (
        <button key={c} type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => insert(c)} data-char={c}
                className="h-8 min-w-7 rounded-md border border-blue-600 bg-white px-1.5 text-base font-bold leading-none text-[#14203f] shadow-sm hover:bg-blue-50 active:bg-blue-600 active:text-white">{c}</button>
      ))}
    </div>
  );
}
