// Satzbildung (WORD_ORDER): the answer is the built sentence; which tiles it used is read back from it. Pure (unit test:
// tests/unit/word-order.test.mjs).

export interface Tile {
  id: string;
  text: string;
}

/** The tile ids that make up `sentence`, in order; [] when the sentence is empty or was not built from these tiles. */
export function usedTiles(sentence: string, tiles: Tile[]): string[] {
  const target = sentence.trim();
  if (!target) return [];
  const longestFirst = [...tiles].sort((a, b) => b.text.length - a.text.length);

  function fit(rest: string, left: Tile[]): string[] | null {
    if (!rest) return [];
    const tried = new Set<string>();
    for (const tile of left) {
      if (tried.has(tile.text)) continue;
      tried.add(tile.text);
      if (rest === tile.text || rest.startsWith(`${tile.text} `)) {
        const next = fit(rest.slice(tile.text.length).trimStart(), left.filter((t) => t.id !== tile.id));
        if (next) return [tile.id, ...next];
      }
    }
    return null;
  }

  return fit(target, longestFirst) ?? [];
}

export function sentenceOf(ids: string[], tiles: Tile[]): string {
  return ids.map((id) => tiles.find((t) => t.id === id)?.text ?? "").filter(Boolean).join(" ");
}

/** `id` moved to position `to` (appended when it was not used yet). */
export function placeTile(ids: string[], id: string, to: number): string[] {
  const without = ids.filter((x) => x !== id);
  const from = ids.indexOf(id);
  const index = from !== -1 && from < to ? to - 1 : to;
  without.splice(Math.max(0, Math.min(index, without.length)), 0, id);
  return without;
}
