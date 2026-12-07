"use client";

import { useRef, type ClipboardEvent, type KeyboardEvent, type RefObject } from "react";

import { type CellInfo, type Dir, type Entry, type Puzzle, cellKey, entryCells, normalizeLetter, shownLetter } from "@/features/games/crossword/lib/grid";
export interface GridProps {
  puzzle: Puzzle;
  cells: Map<string, CellInfo>;
  solved: Record<string, string>;
  typed: Record<string, string>;
  hinted: ReadonlySet<string>;
  wrong: ReadonlySet<string>;
  selected: string | null;
  dir: Dir;
  active: Entry | null;
  disabled?: boolean;
  /** lets the page focus the typing field (e.g. after a clue was tapped) */
  inputRef?: RefObject<HTMLInputElement | null>;
  label: string;
  onSelect: (key: string) => void;
  onLetter: (letter: string) => void;
  onBackspace: () => void;
  onDelete: () => void;
  onArrow: (dRow: number, dCol: number) => void;
  onToggleDir: () => void;
  onNextWord: (back: boolean) => void;
}

/** The playable grid. Cells are real buttons (touch, mouse, screen readers); typing goes through ONE hidden text input that keeps the keyboard open on phones
 * and takes physical keys, composed umlauts (Ä Ö Ü) and ß. Gaps in the grid are not rendered, so they cannot be focused. */
export default function CrosswordGrid(p: GridProps) {
  const ownInput = useRef<HTMLInputElement>(null);
  const input = p.inputRef ?? ownInput;
  const composing = useRef(false);
  const activeKeys = new Set(p.active ? entryCells(p.active) : []);

  function focusInput() {
    input.current?.focus({ preventScroll: true });
  }

  function takeText(value: string) {
    for (const ch of [...value]) {
      const letter = normalizeLetter(ch);
      if (letter) p.onLetter(letter);
    }
  }

  function onKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const arrows: Record<string, [number, number]> = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] };
    if (e.key in arrows) {
      e.preventDefault();
      p.onArrow(...arrows[e.key]);
    } else if (e.key === "Backspace") {
      e.preventDefault();
      p.onBackspace();
    } else if (e.key === "Delete") {
      e.preventDefault();
      p.onDelete();
    } else if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      p.onToggleDir();
    } else if (e.key === "Tab") {
      e.preventDefault();
      p.onNextWord(e.shiftKey);
    }
  }

  function onChange(el: HTMLInputElement) {
    if (composing.current) return;
    takeText(el.value);
    el.value = "";
  }

  function onPaste(e: ClipboardEvent<HTMLInputElement>) {
    e.preventDefault();
    takeText(e.clipboardData.getData("text"));
  }

  return (
    <div className="cw-grid-wrap" style={{ ["--cw-cols" as string]: p.puzzle.cols, ["--cw-rows" as string]: p.puzzle.rows }} data-testid="cw-grid">
      <div className="cw-grid" role="group" aria-label={p.label} style={{ gridTemplateColumns: `repeat(${p.puzzle.cols}, minmax(0, 1fr))` }}>
        {Array.from({ length: p.puzzle.rows * p.puzzle.cols }, (_, i) => {
          const row = Math.floor(i / p.puzzle.cols);
          const col = i % p.puzzle.cols;
          const key = cellKey(row, col);
          const cell = p.cells.get(key);
          if (!cell) return <span key={key} className="cw-gap" aria-hidden="true" />;
          const letter = shownLetter(key, p.solved, p.typed);
          const state = p.solved[key] ? (p.hinted.has(key) ? "hint" : "ok") : p.wrong.has(key) ? "wrong" : letter ? "typed" : "empty";
          return (
            <button key={key} type="button" tabIndex={-1} disabled={p.disabled}
                    data-testid={`cw-cell-${key}`} data-state={state} data-selected={p.selected === key ? "1" : undefined} data-active={activeKeys.has(key) ? "1" : undefined}
                    aria-label={`${row + 1}/${col + 1}${cell.number ? ` · ${cell.number}` : ""}${letter ? ` · ${letter}` : ""}`}
                    onPointerDown={(e) => e.preventDefault() /* keep the keyboard open: the input keeps focus */}
                    onClick={() => {
                      p.onSelect(key);
                      focusInput();
                    }}
                    className="cw-cell">
              {cell.number != null && <span className="cw-num" aria-hidden="true">{cell.number}</span>}
              <span className="cw-letter" aria-hidden="true">{letter}</span>
            </button>
          );
        })}
      </div>
      <input ref={input} className="cw-input" type="text" inputMode="text" autoCapitalize="characters" autoCorrect="off" autoComplete="off" spellCheck={false}
             maxLength={8} aria-label={p.label} data-testid="cw-input" disabled={p.disabled} defaultValue=""
             onKeyDown={onKeyDown} onChange={(e) => onChange(e.currentTarget)} onPaste={onPaste}
             onCompositionStart={() => { composing.current = true; }}
             onCompositionEnd={(e) => { composing.current = false; onChange(e.currentTarget); }} />
    </div>
  );
}
