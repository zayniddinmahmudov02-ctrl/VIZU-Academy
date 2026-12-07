/** Kreuzwortraetsel: pure grid helpers (cells, numbering, navigation, typing). No React, no imports: unit-tested with node --test.
 * Cell keys are "row,col" - the same keys the server uses. Letters are upper case; Ä Ö Ü are one cell; the server accepts A/O/U/S for Ä/Ö/Ü/ß. */

export type Dir = "across" | "down";

export interface Entry {
  id: string;
  number: number;
  dir: Dir;
  row: number;
  col: number;
  length: number;
  clue: string;
  clue_type: "definition" | "gap";
  hint?: string | null;
}

export interface Puzzle {
  rows: number;
  cols: number;
  entries: Entry[];
}

export interface CellInfo {
  key: string;
  row: number;
  col: number;
  /** clue number printed in the corner (only the first cell of a word) */
  number: number | null;
  across: string | null;
  down: string | null;
}

export const cellKey = (row: number, col: number) => `${row},${col}`;

export function parseKey(key: string): [number, number] {
  const [r, c] = key.split(",");
  return [Number(r), Number(c)];
}

export function entryCells(entry: Pick<Entry, "row" | "col" | "length" | "dir">): string[] {
  const out: string[] = [];
  for (let i = 0; i < entry.length; i += 1) out.push(entry.dir === "across" ? cellKey(entry.row, entry.col + i) : cellKey(entry.row + i, entry.col));
  return out;
}

/** Every playable cell with the entries that cross it and the number to print in its corner. */
export function buildCells(puzzle: Puzzle): Map<string, CellInfo> {
  const cells = new Map<string, CellInfo>();
  for (const entry of puzzle.entries) {
    entryCells(entry).forEach((key, index) => {
      const [row, col] = parseKey(key);
      const cell = cells.get(key) ?? { key, row, col, number: null, across: null, down: null };
      cell[entry.dir] = entry.id;
      if (index === 0) cell.number = entry.number;
      cells.set(key, cell);
    });
  }
  return cells;
}

export function entriesByDir(puzzle: Puzzle, dir: Dir): Entry[] {
  return puzzle.entries.filter((e) => e.dir === dir).sort((a, b) => a.number - b.number);
}

export function entryById(puzzle: Puzzle, id: string | null | undefined): Entry | null {
  return puzzle.entries.find((e) => e.id === id) ?? null;
}

/** The entry to highlight when a cell is selected: the one in the wanted direction, else the one crossing in the other direction. */
export function activeEntry(puzzle: Puzzle, cells: Map<string, CellInfo>, key: string, dir: Dir): Entry | null {
  const cell = cells.get(key);
  if (!cell) return null;
  const first = dir === "across" ? cell.across : cell.down;
  const second = dir === "across" ? cell.down : cell.across;
  return entryById(puzzle, first ?? second);
}

/** The direction that really exists at a cell (a cell with only a down word cannot be "across"). */
export function effectiveDir(cells: Map<string, CellInfo>, key: string, dir: Dir): Dir {
  const cell = cells.get(key);
  if (!cell) return dir;
  if (dir === "across") return cell.across ? "across" : "down";
  return cell.down ? "down" : "across";
}

export function toggleDir(cells: Map<string, CellInfo>, key: string, dir: Dir): Dir {
  const cell = cells.get(key);
  if (!cell) return dir;
  const other: Dir = dir === "across" ? "down" : "across";
  return (other === "across" ? cell.across : cell.down) ? other : dir;
}

/** Next / previous cell inside the entry (step +1 / -1); null at the ends. */
export function stepInEntry(entry: Entry, key: string, step: 1 | -1): string | null {
  const keys = entryCells(entry);
  const at = keys.indexOf(key);
  if (at < 0) return null;
  return keys[at + step] ?? null;
}

/** After typing: the next cell of the entry that is not already verified; stays on the last cell at the end of the word. */
export function advance(entry: Entry, key: string, solved: Record<string, string>): string {
  const keys = entryCells(entry);
  const at = keys.indexOf(key);
  for (let i = at + 1; i < keys.length; i += 1) if (!solved[keys[i]]) return keys[i];
  return key;
}

/** Arrow keys: the next playable cell in that direction (gaps in the grid are skipped), or the same cell at the edge. */
export function moveFocus(puzzle: Puzzle, cells: Map<string, CellInfo>, key: string, dRow: number, dCol: number): string {
  const [row, col] = parseKey(key);
  for (let n = 1; n <= Math.max(puzzle.rows, puzzle.cols); n += 1) {
    const r = row + dRow * n;
    const c = col + dCol * n;
    if (r < 0 || c < 0 || r >= puzzle.rows || c >= puzzle.cols) break;
    if (cells.has(cellKey(r, c))) return cellKey(r, c);
  }
  return key;
}

/** The letters of an entry as typed so far (verified letters win); null while a cell is still empty. */
export function entryWord(entry: Entry, solved: Record<string, string>, typed: Record<string, string>): string | null {
  let word = "";
  for (const key of entryCells(entry)) {
    const letter = solved[key] || typed[key];
    if (!letter) return null;
    word += letter;
  }
  return word;
}

/** The first cell worth selecting when a room opens: the first unverified cell of entry 1 (across), else of the first entry. */
export function firstOpenCell(puzzle: Puzzle, solved: Record<string, string>): { key: string; dir: Dir } | null {
  const ordered = [...puzzle.entries].sort((a, b) => a.number - b.number || (a.dir === "across" ? -1 : 1));
  for (const entry of ordered) {
    const open = entryCells(entry).find((k) => !solved[k]);
    if (open) return { key: open, dir: entry.dir };
  }
  return null;
}

/** What the player typed, as one grid letter: A–Z, Ä Ö Ü (any case); ß stays ß (the server folds it to S); anything else is refused (""). */
export function normalizeLetter(input: string): string {
  const ch = (input ?? "").trim();
  if (ch.length === 0 || [...ch].length !== 1) return "";
  if (ch === "ß" || ch === "ẞ") return "ß";
  const upper = ch.toUpperCase();
  return /^[A-ZÄÖÜ]$/.test(upper) ? upper : "";
}

/** The unverified filled cells of the given keys, ready for the check call. */
export function pending(keys: string[], solved: Record<string, string>, typed: Record<string, string>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const key of keys) if (!solved[key] && typed[key]) out[key] = typed[key];
  return out;
}

export function allFilled(cells: Map<string, CellInfo>, solved: Record<string, string>, typed: Record<string, string>): boolean {
  for (const key of cells.keys()) if (!solved[key] && !typed[key]) return false;
  return true;
}

/** Percent of cells verified (0-100) for the progress bar. */
export function percentSolved(cells: Map<string, CellInfo>, solved: Record<string, string>): number {
  return cells.size ? Math.round((100 * Object.keys(solved).filter((k) => cells.has(k)).length) / cells.size) : 0;
}

/** Display letter for a cell: ß typed by the player is shown as typed until the server verified it (then the grid spelling SS is shown as S). */
export function shownLetter(key: string, solved: Record<string, string>, typed: Record<string, string>): string {
  return solved[key] || typed[key] || "";
}
