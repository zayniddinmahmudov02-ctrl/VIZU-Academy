import assert from "node:assert/strict";
import { test } from "node:test";

import {
  activeEntry, advance, allFilled, buildCells, effectiveDir, entryCells, entryWord, firstOpenCell, moveFocus, normalizeLetter, pending, percentSolved, stepInEntry, toggleDir,
} from "../../src/features/games/crossword/lib/grid.ts";

//   0 1 2 3
// 0 H A U S     1 across HAUS (0,0)-(0,3)
// 1 . . . O     2 down  SOFA? -> here: 4 letters down from (0,3): S O N N
// 2 . . . N
// 3 . . . N
const puzzle = {
  rows: 4,
  cols: 4,
  entries: [
    { id: "a", number: 1, dir: "across", row: 0, col: 0, length: 4, clue: "Wohnung", clue_type: "definition" },
    { id: "d", number: 2, dir: "down", row: 0, col: 3, length: 4, clue: "Himmel", clue_type: "definition" },
  ],
};

test("entryCells walks across and down", () => {
  assert.deepEqual(entryCells(puzzle.entries[0]), ["0,0", "0,1", "0,2", "0,3"]);
  assert.deepEqual(entryCells(puzzle.entries[1]), ["0,3", "1,3", "2,3", "3,3"]);
});

test("buildCells numbers only the first cell of a word and joins crossings", () => {
  const cells = buildCells(puzzle);
  assert.equal(cells.size, 7);
  assert.equal(cells.get("0,0").number, 1);
  assert.equal(cells.get("0,1").number, null);
  assert.equal(cells.get("0,3").number, 2); // the down word 2 starts in the last cell of across word 1
  assert.deepEqual([cells.get("0,3").across, cells.get("0,3").down], ["a", "d"]);
  assert.equal(cells.get("2,3").across, null);
  assert.equal(cells.has("1,0"), false);
});

test("direction handling at crossings and single cells", () => {
  const cells = buildCells(puzzle);
  assert.equal(activeEntry(puzzle, cells, "0,3", "down").id, "d");
  assert.equal(activeEntry(puzzle, cells, "0,3", "across").id, "a");
  assert.equal(activeEntry(puzzle, cells, "2,3", "across").id, "d"); // falls back to the word that exists
  assert.equal(effectiveDir(cells, "2,3", "across"), "down");
  assert.equal(toggleDir(cells, "0,3", "across"), "down");
  assert.equal(toggleDir(cells, "0,1", "across"), "across"); // nothing to toggle to
  assert.equal(activeEntry(puzzle, cells, "9,9", "across"), null);
});

test("advance skips verified cells and stays at the end", () => {
  const entry = puzzle.entries[0];
  assert.equal(advance(entry, "0,0", {}), "0,1");
  assert.equal(advance(entry, "0,0", { "0,1": "A" }), "0,2");
  assert.equal(advance(entry, "0,2", { "0,3": "S" }), "0,2");
  assert.equal(advance(entry, "0,3", {}), "0,3");
  assert.equal(stepInEntry(entry, "0,0", -1), null);
  assert.equal(stepInEntry(entry, "0,1", -1), "0,0");
  assert.equal(stepInEntry(entry, "0,3", 1), null);
});

test("arrow keys jump over gaps and stop at the edge", () => {
  const cells = buildCells(puzzle);
  assert.equal(moveFocus(puzzle, cells, "0,0", 0, 1), "0,1");
  assert.equal(moveFocus(puzzle, cells, "0,0", 1, 0), "0,0"); // nothing below
  assert.equal(moveFocus(puzzle, cells, "0,3", 1, 0), "1,3");
  assert.equal(moveFocus(puzzle, cells, "3,3", 1, 0), "3,3");
  assert.equal(moveFocus(puzzle, cells, "1,3", 0, -1), "1,3");
});

test("entryWord needs every cell; verified letters win over typed ones", () => {
  const entry = puzzle.entries[0];
  assert.equal(entryWord(entry, {}, { "0,0": "H", "0,1": "A", "0,2": "U" }), null);
  assert.equal(entryWord(entry, { "0,3": "S" }, { "0,0": "H", "0,1": "A", "0,2": "U", "0,3": "X" }), "HAUS");
});

test("normalizeLetter accepts German letters only", () => {
  assert.equal(normalizeLetter("a"), "A");
  assert.equal(normalizeLetter("ü"), "Ü");
  assert.equal(normalizeLetter("Ö"), "Ö");
  assert.equal(normalizeLetter("ß"), "ß");
  for (const bad of ["", " ", "1", "-", "ab", "é", "😀", "\n"]) assert.equal(normalizeLetter(bad), "", JSON.stringify(bad));
});

test("pending sends only unverified typed cells", () => {
  assert.deepEqual(pending(["0,0", "0,1", "0,2"], { "0,0": "H" }, { "0,0": "X", "0,1": "A" }), { "0,1": "A" });
});

test("progress helpers", () => {
  const cells = buildCells(puzzle);
  assert.equal(percentSolved(cells, {}), 0);
  assert.equal(percentSolved(cells, { "0,0": "H", "0,1": "A", "9,9": "Z" }), Math.round((100 * 2) / 7));
  assert.equal(allFilled(cells, {}, {}), false);
  const full = Object.fromEntries([...cells.keys()].map((k) => [k, "A"]));
  assert.equal(allFilled(cells, full, {}), true);
  assert.equal(allFilled(cells, {}, full), true);
});

test("firstOpenCell picks the first unverified cell of the first word", () => {
  assert.deepEqual(firstOpenCell(puzzle, {}), { key: "0,0", dir: "across" });
  assert.deepEqual(firstOpenCell(puzzle, { "0,0": "H", "0,1": "A", "0,2": "U", "0,3": "S" }), { key: "1,3", dir: "down" });
  assert.equal(firstOpenCell(puzzle, Object.fromEntries([...buildCells(puzzle).keys()].map((k) => [k, "A"]))), null);
});
