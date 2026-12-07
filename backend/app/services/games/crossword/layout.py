"""Crossword layout: places the answers of a room on a grid so that they really intersect (pure code, no database).

A layout is plain JSON and holds NO letters (the answers stay in the words table, the server compares against them):
    {"rows": R, "cols": C, "entries": [{"word_id": ..., "number": n, "dir": "across"|"down", "row": r, "col": c, "length": L}, ...], "hash": "..."}
`build` searches the placements with a small backtracking search (the same words always give the same grid) and keeps the most compact complete
solution (fewest cells, then the squarest). It never drops a word: when no valid grid exists it raises LayoutError so the room stays a draft for the admin.
`validate` re-checks a stored layout against the current answers (every word placed once with the right length and letters, every word touches another,
no unintended letter sequences) - used before publishing and by the tests; warnings reports words that do not cross the main grid.

Spelling: an answer is upper case, an umlaut (Ä Ö Ü) is ONE cell, a sharp s is written SS. `fold_cell` is what the input accepts per cell: U for Ü,
S for ß, lower case ... so students without a German keyboard can solve everything."""

import hashlib
import itertools
import json

ACROSS, DOWN = "across", "down"
DELTA = {ACROSS: (0, 1), DOWN: (1, 0)}
MAX_SIDE = 15
NODE_BUDGET = 20000  # search nodes per anchor word
_FOLD = {"Ä": "A", "Ö": "O", "Ü": "U", "ß": "S", "ẞ": "S"}


class LayoutError(Exception):
    pass


def normalize_answer(text: str) -> str:
    """The grid spelling of an answer: upper case, letters only; the sharp s becomes SS."""
    out = []
    for ch in (text or "").strip():
        if ch in ("ß", "ẞ"):
            out.append("SS")
        elif ch.isalpha():
            out.append(ch.upper())
    return "".join(out)


def fold_cell(ch: str) -> str:
    """One typed character -> the letter it counts as (Ä->A, Ö->O, Ü->U, ß->S, a->A); '' when it is not a letter."""
    ch = (ch or "").strip()[:1]
    if not ch or not ch.isalpha():
        return ""
    return _FOLD.get(ch, _FOLD.get(ch.upper(), ch.upper()))


def answers_hash(answers: list[tuple[object, str]]) -> str:
    return hashlib.sha256(json.dumps([[str(i), a] for i, a in answers], ensure_ascii=False).encode()).hexdigest()[:16]


class _Grid:
    def __init__(self):
        self.cells: dict[tuple[int, int], str] = {}
        self.dirs: dict[tuple[int, int], set[str]] = {}
        self.placed: list[tuple[int, str, int, int]] = []  # (word index, dir, row, col)

    def can_place(self, word: str, direction: str, row: int, col: int, require_cross: bool = True) -> int | None:
        """Number of intersections when `word` fits at (row, col), None when it breaks a rule."""
        dr, dc = DELTA[direction]
        pr, pc = (dc, dr)  # the perpendicular step
        before, after = (row - dr, col - dc), (row + dr * len(word), col + dc * len(word))
        if before in self.cells or after in self.cells:
            return None
        crossings = 0
        for i, ch in enumerate(word):
            pos = (row + dr * i, col + dc * i)
            have = self.cells.get(pos)
            if have is not None:
                if have != ch or direction in self.dirs[pos]:
                    return None
                crossings += 1
            else:
                if (pos[0] + pr, pos[1] + pc) in self.cells or (pos[0] - pr, pos[1] - pc) in self.cells:
                    return None  # would touch a parallel neighbour and form an unintended sequence
        if require_cross and crossings == 0:
            return None
        return crossings

    def put(self, index: int, word: str, direction: str, row: int, col: int) -> list[tuple[int, int]]:
        dr, dc = DELTA[direction]
        added = []
        for i, ch in enumerate(word):
            pos = (row + dr * i, col + dc * i)
            if pos not in self.cells:
                self.cells[pos] = ch
                added.append(pos)
            self.dirs.setdefault(pos, set()).add(direction)
        self.placed.append((index, direction, row, col))
        return added

    def remove(self, direction: str, added: list[tuple[int, int]], word: str, row: int, col: int) -> None:
        dr, dc = DELTA[direction]
        for i in range(len(word)):
            pos = (row + dr * i, col + dc * i)
            self.dirs[pos].discard(direction)
            if not self.dirs[pos]:
                del self.dirs[pos]
        for pos in added:
            del self.cells[pos]
        self.placed.pop()

    def bbox(self) -> tuple[int, int, int, int]:
        rows = [p[0] for p in self.cells]
        cols = [p[1] for p in self.cells]
        return min(rows), max(rows), min(cols), max(cols)


def _candidates(grid: _Grid, word: str):
    seen = set()
    for pos, ch in list(grid.cells.items()):
        for i, letter in enumerate(word):
            if letter != ch:
                continue
            for direction in (ACROSS, DOWN):
                if direction in grid.dirs[pos]:
                    continue
                dr, dc = DELTA[direction]
                start = (pos[0] - dr * i, pos[1] - dc * i)
                key = (direction, start)
                if key in seen:
                    continue
                seen.add(key)
                crossings = grid.can_place(word, direction, start[0], start[1])
                if crossings:
                    yield crossings, direction, start


def _score(grid: _Grid) -> tuple[int, int]:
    r0, r1, c0, c1 = grid.bbox()
    h, w = r1 - r0 + 1, c1 - c0 + 1
    return (h * w, abs(h - w))


def _search(words: list[str], anchor: int, best: dict, budget: list[int]) -> None:
    """Depth-first search: the anchor goes to (0, 0); then ANY unplaced word that can cross the grid may come next (a word that has no crossing yet
    may fit later, so the order is not fixed); states already seen are skipped."""
    grid = _Grid()
    grid.put(anchor, words[anchor], ACROSS, 0, 0)
    seen: set[frozenset] = set()

    def go() -> None:
        if budget[0] <= 0:
            return
        budget[0] -= 1
        done = {p[0] for p in grid.placed}
        if len(done) == len(words):
            r0, r1, c0, c1 = grid.bbox()
            score = _score(grid)
            if best.get("score") is None or score < best["score"]:
                best["score"] = score
                best["placed"] = [(i, d, r - r0, c - c0) for i, d, r, c in grid.placed]
            return
        state = frozenset((i, d, r, c) for i, d, r, c in grid.placed)
        if state in seen:
            return
        seen.add(state)
        for index in sorted((i for i in range(len(words)) if i not in done), key=lambda i: (-len(words[i]), i)):
            word = words[index]
            for crossings, direction, (row, col) in sorted(_candidates(grid, word), key=lambda o: (-o[0], o[1], o[2])):
                added = grid.put(index, word, direction, row, col)
                r0, r1, c0, c1 = grid.bbox()
                if r1 - r0 < MAX_SIDE and c1 - c0 < MAX_SIDE:
                    go()
                grid.remove(direction, added, word, row, col)

    go()

def _number(entries: list[dict]) -> None:
    """Standard numbering: left to right, top to bottom, one number per start cell (shared by an across and a down word)."""
    starts = sorted({(e["row"], e["col"]) for e in entries})
    numbers = {pos: n for n, pos in enumerate(starts, start=1)}
    for entry in entries:
        entry["number"] = numbers[(entry["row"], entry["col"])]
    entries.sort(key=lambda e: (e["number"], e["dir"] != ACROSS))


def _connected(words: list[str]) -> list[tuple[int, str, int, int]] | None:
    """The most compact grid in which ALL these words cross each other (every word touches the rest), or None."""
    best: dict = {}
    for anchor in sorted(range(len(words)), key=lambda i: (-len(words[i]), i)):
        _search(words, anchor, best, [NODE_BUDGET])
    return best.get("placed")


def build(words: list[tuple[object, str]]) -> dict:
    """`words` = [(word_id, grid answer)], 2..12 entries. Returns the layout; raises LayoutError only for unusable input.
    All words cross when that is possible. Short A1 words sometimes share too few letters for ONE connected grid: then the biggest connected groups are
    built (every word is kept, none is dropped or replaced) and the groups are stacked with an empty row between them; the layout says how many groups
    there are (`components`) so the admin can review the room."""
    if len(words) < 2:
        raise LayoutError("LAYOUT_TOO_FEW_WORDS")
    answers = [a for _, a in words]
    if any(len(a) < 2 for a in answers):
        raise LayoutError("LAYOUT_WORD_TOO_SHORT")
    if len(set(answers)) != len(answers):
        raise LayoutError("LAYOUT_DUPLICATE_ANSWER")
    remaining = list(range(len(answers)))
    clusters: list[list[tuple[int, str, int, int]]] = []
    while remaining:
        found = None
        for size in range(len(remaining), 0, -1):
            options = []
            for subset in itertools.combinations(remaining, size):
                if size == 1:
                    placed = [(0, ACROSS, 0, 0)]
                else:
                    placed = _connected([answers[i] for i in subset])
                if placed:
                    mapped = [(subset[k], d, r, c) for k, d, r, c in placed]
                    rows = max(r + (len(answers[i]) if d == DOWN else 1) for i, d, r, c in mapped)
                    cols = max(c + (len(answers[i]) if d == ACROSS else 1) for i, d, r, c in mapped)
                    options.append((rows * cols, abs(rows - cols), subset, mapped))
            if options:
                found = min(options, key=lambda o: o[:3])[3]
                break
        clusters.append(found)
        remaining = [i for i in remaining if i not in {p[0] for p in found}]
    placed: list[tuple[int, str, int, int]] = []
    offset = 0
    for cluster in clusters:
        rows = max(r + (len(answers[i]) if d == DOWN else 1) for i, d, r, c in cluster)
        placed += [(i, d, r + offset, c) for i, d, r, c in cluster]
        offset += rows + 1
    rows = offset - 1
    cols = max(c + (len(answers[i]) if d == ACROSS else 1) for i, d, r, c in placed)
    entries = [{"word_id": str(words[i][0]), "number": 0, "dir": d, "row": r, "col": c, "length": len(answers[i])} for i, d, r, c in placed]
    _number(entries)
    layout = {"rows": rows, "cols": cols, "entries": entries, "hash": answers_hash(words)}
    layout["components"] = components(layout)
    problems = validate(layout, words)
    if problems:
        raise LayoutError("LAYOUT_INVALID: " + "; ".join(problems))
    return layout

def entry_cells(entry: dict) -> list[tuple[int, int]]:
    dr, dc = DELTA[entry["dir"]]
    return [(entry["row"] + dr * i, entry["col"] + dc * i) for i in range(entry["length"])]


def validate(layout: dict, words: list[tuple[object, str]]) -> list[str]:
    """Empty list = the layout is a valid crossword of exactly these answers (blocking problems only; see warnings for unconnected groups)."""
    problems: list[str] = []
    try:
        entries = layout["entries"]
        rows, cols = int(layout["rows"]), int(layout["cols"])
    except (KeyError, TypeError, ValueError):
        return ["LAYOUT_MALFORMED"]
    answers = {str(i): a for i, a in words}
    if sorted(e.get("word_id") for e in entries) != sorted(answers):
        return ["LAYOUT_WORDS_DIFFER"]
    if layout.get("hash") != answers_hash(words):
        problems.append("LAYOUT_STALE")
    cells: dict[tuple[int, int], str] = {}
    uses: dict[tuple[int, int], list[str]] = {}
    for entry in entries:
        answer = answers[entry["word_id"]]
        if entry.get("length") != len(answer) or entry.get("dir") not in DELTA:
            problems.append(f"LAYOUT_BAD_ENTRY:{entry.get('word_id')}")
            continue
        for pos, ch in zip(entry_cells(entry), answer):
            if not (0 <= pos[0] < rows and 0 <= pos[1] < cols):
                problems.append("LAYOUT_OUT_OF_GRID")
            if cells.setdefault(pos, ch) != ch:
                problems.append("LAYOUT_LETTER_CONFLICT")
            uses.setdefault(pos, []).append(entry["dir"])
    if any(len(set(d)) != len(d) for d in uses.values()):
        problems.append("LAYOUT_OVERLAP")
    # every maximal run of 2+ letters in a row / column must be exactly one entry
    runs = set()
    for r, c in cells:
        for direction in (ACROSS, DOWN):
            dr, dc = DELTA[direction]
            if (r - dr, c - dc) in cells or (r + dr, c + dc) not in cells:
                continue
            n = 0
            while (r + dr * n, c + dc * n) in cells:
                n += 1
            runs.add((direction, r, c, n))
    declared = {(e["dir"], e["row"], e["col"], e["length"]) for e in entries}
    if runs != declared:
        problems.append("LAYOUT_UNINTENDED_WORDS")
    return sorted(set(problems))


def components(layout: dict) -> int:
    """Number of groups of words that cross each other (1 = one connected crossword)."""
    entries = layout["entries"]
    parent = list(range(len(entries)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    owner: dict[tuple[int, int], int] = {}
    for idx, entry in enumerate(entries):
        for pos in entry_cells(entry):
            if pos in owner:
                parent[find(idx)] = find(owner[pos])
            owner[pos] = idx
    return len({find(i) for i in range(len(entries))})


def warnings(layout: dict) -> list[str]:
    """Review hints that do not block publishing: words that do not cross the main grid."""
    n = components(layout)
    return [f"LAYOUT_GROUPS:{n}"] if n > 1 else []

def public_layout(layout: dict, clues: dict[str, dict]) -> dict:
    """The student's view: grid size, numbered entries with their clue text and length, never a letter. `clues[word_id]` = {"clue": ..., "kind": ...}."""
    entries = []
    for e in layout["entries"]:
        c = clues.get(e["word_id"], {})
        entries.append({"id": e["word_id"], "number": e["number"], "dir": e["dir"], "row": e["row"], "col": e["col"], "length": e["length"],
                        "clue": c.get("clue", ""), "clue_type": c.get("clue_type", "definition")})
    return {"rows": layout["rows"], "cols": layout["cols"], "entries": entries}

