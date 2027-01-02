// Pure rules of the read-along audio book: which word is spoken now, what of its line is already read, which word a tap means.

/** [page, line, x, y, w, h, startMs, endMs] — x, y, w, h in 1/10000 of the page; words are in the order they are spoken */
export type ReadWord = [number, number, number, number, number, number, number, number];
export interface ReadChapter { title: string; start_ms: number; page: number }
/** a rectangle in percent of the page */
export interface Box { left: number; top: number; width: number; height: number }

const [PAGE, LINE, X, Y, W, H, START, END] = [0, 1, 2, 3, 4, 5, 6, 7];

/** last index whose value is <= ms; -1 when ms is before the first */
function lastAtOrBefore<T>(items: T[], ms: number, at: (item: T) => number): number {
  let lo = 0;
  let hi = items.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (at(items[mid]) <= ms) lo = mid + 1;
    else hi = mid;
  }
  return lo - 1;
}

/** the word being spoken (or spoken last, in a pause); -1 before the first word */
export const wordAt = (words: ReadWord[], ms: number) => lastAtOrBefore(words, ms, (w) => w[START]);

export const chapterAt = (chapters: ReadChapter[], ms: number) => lastAtOrBefore(chapters, ms, (c) => c.start_ms);

const box = (x: number, y: number, w: number, h: number): Box => ({ left: x / 100, top: y / 100, width: w / 100, height: h / 100 });

/** The lines of the page that were read before the word `first` (the first word of the line being read). */
export function readLines(words: ReadWord[], first: number): Box[] {
  const page = words[first]?.[PAGE];
  const out: Box[] = [];
  let end = first - 1;
  while (end >= 0 && words[end][PAGE] === page) {
    let start = end;
    while (start > 0 && words[start - 1][LINE] === words[end][LINE] && words[start - 1][PAGE] === page) start -= 1;
    const line = words.slice(start, end + 1);
    const top = Math.min(...line.map((w) => w[Y]));
    out.push(box(words[start][X], top, words[end][X] + words[end][W] - words[start][X], Math.max(...line.map((w) => w[Y] + w[H])) - top));
    end = start - 1;
  }
  return out.reverse();
}

/** The highlight at `ms`: the page, the part of the line read so far (it grows with the voice), the word being spoken and where that line begins. */
export function highlight(words: ReadWord[], ms: number): { index: number; first: number; page: number; line: Box; word: Box } | null {
  const i = wordAt(words, ms);
  if (i < 0) return null;
  const word = words[i];
  let first = i;
  while (first > 0 && words[first - 1][LINE] === word[LINE] && words[first - 1][PAGE] === word[PAGE]) first -= 1;
  const spoken = word[END] > word[START] ? Math.min(1, (ms - word[START]) / (word[END] - word[START])) : 1;
  const top = Math.min(...words.slice(first, i + 1).map((w) => w[Y]));
  const bottom = Math.max(...words.slice(first, i + 1).map((w) => w[Y] + w[H]));
  const left = words[first][X];
  return { index: i, first, page: word[PAGE], line:box(left, top, word[X] + word[W] * spoken - left, bottom - top), word: box(word[X], top, word[W], bottom - top) };
}

/** The word a tap at (px, py), in 1/10000 of page `page`, means: the word under it, else the nearest one of that line; -1 away from any text. */
export function wordAtPoint(words: ReadWord[], page: number, px: number, py: number): number {
  let best = -1;
  let distance = Infinity;
  for (let i = 0; i < words.length; i += 1) {
    const word = words[i];
    if (word[PAGE] !== page) continue;
    const dy = Math.max(0, word[Y] - py, py - word[Y] - word[H]);
    if (dy > 60) continue; // another line
    const d = Math.max(0, word[X] - px, px - word[X] - word[W]) + dy * 10;
    if (d < distance) { best = i; distance = d; }
  }
  return distance <= 1500 ? best : -1;
}

export const clockText = (ms: number) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};
