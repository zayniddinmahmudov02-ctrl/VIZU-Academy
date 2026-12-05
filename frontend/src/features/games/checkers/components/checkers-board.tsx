"use client";

import { useState } from "react";
import { Crown } from "lucide-react";

import { fileLabels, gridCells, movablePieces, mustCapture, nextSquares, pendingCaptures, pieceAt, rankLabels, tap } from "@/features/games/checkers/lib/board";
import type { Color, LegalMove } from "@/features/games/checkers/services/checkers-service";
import { cn } from "@/lib/utils";

/** The 10x10 board. It draws the position the server sent and collects a move as `[from, landing…]`; the server decides whether it is legal.
 * Squares are real buttons (mouse, touch and keyboard), numbered 1–50 like FMJD notation. `legal` is empty while it is not the player's turn. */
export default function CheckersBoard({ board, ply, myColor, legal, lastMove, interactive, busy, onMove, label }: {
  board: string;
  ply: number;
  myColor: Color;
  legal: LegalMove[];
  lastMove: { path: number[]; captured: number[] } | null;
  interactive: boolean;
  busy: boolean;
  onMove: (path: number[]) => void;
  label: string;
}) {
  // the selection belongs to one position: a new ply (own move, opponent's move, reload) clears it without an effect
  const [sel, setSel] = useState<{ ply: number; prefix: number[] }>({ ply, prefix: [] });
  const prefix = sel.ply === ply ? sel.prefix : [];
  const canPlay = interactive && !busy && legal.length > 0;

  const movable = canPlay ? movablePieces(legal) : new Set<number>();
  const forced = canPlay && mustCapture(legal);
  const targets = new Set(canPlay ? nextSquares(legal, prefix) : []);
  const victims = canPlay ? pendingCaptures(legal, prefix) : new Set<number>();
  const chosen = new Set(prefix);
  const lastPath = new Set(lastMove?.path ?? []);
  const landed = lastMove ? lastMove.path[lastMove.path.length - 1] : -1;
  const cells = gridCells(myColor);

  function onTap(n: number) {
    if (!canPlay) return;
    const r = tap(legal, prefix, n);
    if (r.kind === "move") {
      setSel({ ply, prefix: [] });
      onMove(r.path);
    } else if (r.kind === "select") {
      setSel({ ply, prefix: r.prefix });
    }
  }

  return (
    <div className="ck-board" data-testid="checkers-board" data-my-color={myColor} data-ply={ply} data-interactive={canPlay ? "1" : "0"} role="group" aria-label={label}>
      <div className="grid grid-cols-[1.1rem_minmax(0,1fr)] grid-rows-[minmax(0,1fr)_1.1rem] gap-x-1">
        <div className="grid grid-rows-10" aria-hidden="true">
          {rankLabels(myColor).map((r) => <span key={r} className="ck-label grid place-items-center">{r}</span>)}
        </div>
        <div className="ck-grid" data-testid="checkers-grid">
          {cells.map((n, i) => {
            if (n === null) return <div key={`l${i}`} className="ck-cell" aria-hidden="true" />;
            const piece = pieceAt(board, n);
            const mine = piece?.color === myColor;
            const target = targets.has(n);
            const isCaptureTarget = target && legal.some((m) => m.captured.length > 0 && m.path[prefix.length] === n);
            const playable = canPlay && (target || movable.has(n));
            return (
              <button key={n} type="button" className="ck-cell" data-dark="1" data-square={n + 1} data-testid={`sq-${n + 1}`} data-piece={board[n] === "." ? "" : board[n]}
                      data-last={lastPath.has(n) ? "1" : undefined} data-landed={n === landed ? "1" : undefined} data-selected={chosen.has(n) ? "1" : undefined}
                      data-movable={playable && mine && movable.has(n) && prefix.length === 0 ? "1" : undefined}
                      data-must={playable && mine && forced && movable.has(n) && prefix.length === 0 ? "1" : undefined}
                      data-victim={victims.has(n) ? "1" : undefined} data-playable={playable ? "1" : undefined} data-target={target ? "1" : undefined}
                      disabled={!canPlay}
                      aria-label={`${n + 1}${piece ? ` ${piece.color === "w" ? "W" : "B"}${piece.king ? " K" : ""}` : ""}`}
                      onClick={() => onTap(n)}>
                <span className="ck-num">{n + 1}</span>
                {piece && (
                  <span className="ck-piece" data-color={piece.color} data-king={piece.king ? "1" : undefined}>
                    {piece.king && <Crown className="ck-crown" strokeWidth={2.4} aria-hidden="true" />}
                  </span>
                )}
                {target && <span className="ck-target" data-capture={isCaptureTarget ? "1" : undefined} aria-hidden="true" />}
              </button>
            );
          })}
        </div>
        <span aria-hidden="true" />
        <div className="grid grid-cols-10" aria-hidden="true">
          {fileLabels(myColor).map((f) => <span key={f} className={cn("ck-label")}>{f}</span>)}
        </div>
      </div>
    </div>
  );
}
