/** Pure helpers for the Dame board UI (unit-tested in tests/unit/checkers-board.test.mjs). The server is the judge: these only draw and collect input. */

import type { Color, LegalMove, MoveRow } from "../services/checkers-service";

/** Board = 50 chars, index 0..49 (notation number = index + 1): `.` empty, `w`/`W` white man/king, `b`/`B` black man/king. */
export const SQUARES = 50;

export function squareRow(n: number): number {
  return Math.floor(n / 5);
}

/** Column 0..9 of dark square n (row 0 is Black's back row; even rows start on column 1). */
export function squareCol(n: number): number {
  return 2 * (n % 5) + (squareRow(n) % 2 === 0 ? 1 : 0);
}

/** Dark square at (row, col), or null for a light square / outside the board. */
export function squareAt(row: number, col: number): number | null {
  if (row < 0 || row > 9 || col < 0 || col > 9 || (row + col) % 2 === 0) return null;
  return row * 5 + Math.floor(col / 2);
}

/** Where a square is drawn: White sees row 9 at the bottom, Black sees the board turned by 180°. */
export function displayPos(n: number, mine: Color): { x: number; y: number } {
  const row = squareRow(n);
  const col = squareCol(n);
  return mine === "w" ? { x: col, y: row } : { x: 9 - col, y: 9 - row };
}

/** The 10x10 grid in drawing order (top-left first): the square index of every dark cell, null for light ones. */
export function gridCells(mine: Color): (number | null)[] {
  const cells: (number | null)[] = [];
  for (let y = 0; y < 10; y++) {
    for (let x = 0; x < 10; x++) {
      const row = mine === "w" ? y : 9 - y;
      const col = mine === "w" ? x : 9 - x;
      cells.push(squareAt(row, col));
    }
  }
  return cells;
}

export const FILES = "abcdefghij";

/** Frame labels in drawing order: files a–j along the bottom, ranks 10..1 along the side (from the viewer's side). */
export function fileLabels(mine: Color): string[] {
  return (mine === "w" ? [...FILES] : [...FILES].reverse()).map((c) => c);
}

export function rankLabels(mine: Color): number[] {
  const top = mine === "w" ? [10, 9, 8, 7, 6, 5, 4, 3, 2, 1] : [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
  return top;
}

export function pieceAt(board: string, n: number): { color: Color; king: boolean } | null {
  const c = board[n];
  if (!c || c === ".") return null;
  return { color: c.toLowerCase() === "w" ? "w" : "b", king: c === "W" || c === "B" };
}

/** Pieces that may be moved right now (the server only lists legal moves, so a mandatory capture already filters the rest). */
export function movablePieces(legal: LegalMove[]): Set<number> {
  return new Set(legal.map((m) => m.path[0]));
}

export function mustCapture(legal: LegalMove[]): boolean {
  return legal.length > 0 && legal.every((m) => m.captured.length > 0);
}

const startsWith = (path: number[], prefix: number[]) => prefix.every((s, i) => path[i] === s);

/** Squares the player can tap next after having chosen `prefix` (origin and the landing squares so far). */
export function nextSquares(legal: LegalMove[], prefix: number[]): number[] {
  if (prefix.length === 0) return [];
  const out = new Set<number>();
  for (const m of legal) if (m.path.length > prefix.length && startsWith(m.path, prefix)) out.add(m.path[prefix.length]);
  return [...out];
}

/** The complete legal move equal to `prefix`, if the player has just finished one. */
export function completedMove(legal: LegalMove[], prefix: number[]): LegalMove | null {
  return legal.find((m) => m.path.length === prefix.length && startsWith(m.path, prefix)) ?? null;
}

/** Pieces that the moves still possible after `prefix` would take (shown as targets while a multi-jump is being entered). */
export function pendingCaptures(legal: LegalMove[], prefix: number[]): Set<number> {
  const out = new Set<number>();
  if (prefix.length === 0) return out;
  for (const m of legal) if (startsWith(m.path, prefix)) for (const c of m.captured) out.add(c);
  return out;
}

/** One tap on a dark square → the new partial path, a finished move, or "no-op". */
export type TapResult = { kind: "select"; prefix: number[] } | { kind: "move"; path: number[] } | { kind: "none" };

export function tap(legal: LegalMove[], prefix: number[], square: number): TapResult {
  if (prefix.length > 0 && nextSquares(legal, prefix).includes(square)) {
    const next = [...prefix, square];
    const done = completedMove(legal, next);
    return done ? { kind: "move", path: done.path } : { kind: "select", prefix: next };
  }
  if (movablePieces(legal).has(square)) return prefix.length === 1 && prefix[0] === square ? { kind: "select", prefix: [] } : { kind: "select", prefix: [square] };
  return prefix.length > 0 ? { kind: "select", prefix: [] } : { kind: "none" };
}

/** `32-28` / `28x19x10` for display of a path (numbers 1..50). */
export function notationOf(path: number[], captured: number[]): string {
  return path.map((s) => s + 1).join(captured.length ? "x" : "-");
}

export function formatClock(ms: number): string {
  const total = Math.max(0, Math.ceil(ms / 1000));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

/** Remaining time of one side as displayed: the running side loses the time that passed since the state was received. */
export function clockMs(baseMs: number, running: boolean, receivedAt: number, now: number): number {
  return running ? Math.max(0, baseMs - Math.max(0, now - receivedAt)) : baseMs;
}

/** Add the moves of a poll to the ones already known (by ply), sorted. */
export function mergeMoves(known: MoveRow[], incoming: MoveRow[]): MoveRow[] {
  if (incoming.length === 0) return known;
  const byPly = new Map(known.map((m) => [m.ply, m]));
  for (const m of incoming) byPly.set(m.ply, m);
  return [...byPly.values()].sort((a, b) => a.ply - b.ply);
}

export function lastPly(moves: MoveRow[]): number {
  return moves.length ? moves[moves.length - 1].ply : 0;
}

/** Moves that arrived after `shown` (the last ply whose card was already handled). The first load passes the current ply, so a reload shows no card. */
export function freshMoves(moves: MoveRow[], shown: number): MoveRow[] {
  return moves.filter((m) => m.ply > shown && m.card);
}

/** Cards waiting to be shown: every new move has one, but a tab that was hidden for a long time only replays the newest few. */
export function cardQueue(fresh: MoveRow[], max = 2): MoveRow[] {
  return fresh.slice(-max);
}

/** Polling interval (ms): fast during a game, slower while waiting, off when over. */
export function pollMs(status: string | undefined, hidden: boolean): number | false {
  if (status === "finished" || status === "cancelled") return false;
  if (hidden) return 3000;
  return status === "active" ? 800 : 1500;
}

/** Moves as numbered pairs for the history list: `[1, "32-28", "19-23"]`. */
export function movePairs(moves: MoveRow[]): { no: number; white: MoveRow | null; black: MoveRow | null }[] {
  const out: { no: number; white: MoveRow | null; black: MoveRow | null }[] = [];
  for (const m of moves) {
    const no = Math.ceil(m.ply / 2);
    let row = out[out.length - 1];
    if (!row || row.no !== no) {
      row = { no, white: null, black: null };
      out.push(row);
    }
    if (m.color === "w") row.white = m;
    else row.black = m;
  }
  return out;
}

export function winRatePct(rate: number): string {
  return `${Math.round(rate * 100)}%`;
}

export function signed(n: number | null | undefined): string {
  if (n === null || n === undefined) return "–";
  return n > 0 ? `+${n}` : String(n);
}
