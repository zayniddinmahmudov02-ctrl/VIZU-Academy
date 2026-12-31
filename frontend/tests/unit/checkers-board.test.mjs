import assert from "node:assert/strict";
import { test } from "node:test";

import {
  cardQueue, clockMs, completedMove, displayPos, formatClock, freshMoves, gridCells, mergeMoves, movePairs, mustCapture, nextSquares, notationOf, pendingCaptures,
  fileLabels, formatDaily, pieceAt, pollMs, rankLabels, sizeOf, squareAt, squareCol, squareName, squareRow, tap,
} from "../../src/features/games/checkers/lib/board.ts";

const move = (ply, card = true) => ({ ply, color: ply % 2 ? "w" : "b", path: [ply, ply + 5], captured: [], notation: `${ply}`, card: card ? { id: null, german: `W${ply}`, uzbek: "x" } : null });

test("square geometry matches the server rules (bottom-left is a dark square)", () => {
  assert.equal(squareRow(45), 9);
  assert.equal(squareCol(45), 0); // 46 = bottom-left corner
  assert.equal(squareCol(0), 1); // 1 = top row, second column
  assert.equal(squareAt(9, 0), 45);
  assert.equal(squareAt(0, 0), null); // light square
  assert.equal(squareAt(0, 9), 4);
  for (let n = 0; n < 50; n++) assert.equal(squareAt(squareRow(n), squareCol(n)), n);
});

test("the board is turned for Black and covers all 50 dark squares once", () => {
  for (const color of ["w", "b"]) {
    const cells = gridCells(color).filter((c) => c !== null);
    assert.equal(cells.length, 50);
    assert.equal(new Set(cells).size, 50);
  }
  assert.deepEqual(displayPos(45, "w"), { x: 0, y: 9 });
  assert.deepEqual(displayPos(45, "b"), { x: 9, y: 0 });
  assert.equal(gridCells("w")[90], 45); // bottom-left cell of White's view
  assert.equal(gridCells("b")[90], 4); // bottom-left cell of Black's view is the top-right corner of the board (square 5)
});

test("Shashka 8x8 geometry: 32 dark squares, bottom-left a1, files a-h, ranks 8..1", () => {
  assert.equal(sizeOf("b".repeat(12) + ".".repeat(8) + "w".repeat(12)), 8);
  assert.equal(sizeOf("b".repeat(20) + ".".repeat(10) + "w".repeat(20)), 10);
  assert.equal(sizeOf(32), 8);
  assert.equal(squareRow(28, 8), 7);
  assert.equal(squareCol(28, 8), 0); // a1
  assert.equal(squareCol(0, 8), 1); // b8
  assert.equal(squareAt(7, 0, 8), 28);
  assert.equal(squareAt(0, 0, 8), null);
  assert.equal(squareAt(8, 1, 8), null); // outside the 8x8 board
  for (let n = 0; n < 32; n++) assert.equal(squareAt(squareRow(n, 8), squareCol(n, 8), 8), n);
  for (const color of ["w", "b"]) {
    const cells = gridCells(color, 8);
    assert.equal(cells.length, 64);
    assert.equal(new Set(cells.filter((c) => c !== null)).size, 32);
  }
  assert.deepEqual(displayPos(28, "w", 8), { x: 0, y: 7 });
  assert.deepEqual(displayPos(28, "b", 8), { x: 7, y: 0 });
  assert.equal(gridCells("w", 8)[56], 28); // bottom-left cell of White's view
  assert.deepEqual(fileLabels("w", 8), ["a", "b", "c", "d", "e", "f", "g", "h"]);
  assert.deepEqual(fileLabels("b", 8)[0], "h");
  assert.deepEqual(rankLabels("w", 8), [8, 7, 6, 5, 4, 3, 2, 1]);
  assert.equal(squareName(28, 8), "a1");
  assert.equal(squareName(3, 8), "h8");
  assert.equal(squareName(31, 8), "g1");
  assert.equal(notationOf([21, 14], [], 8), "c3-d4".replace("d4", squareName(14, 8)));
  assert.equal(notationOf([28, 21], [24], 8), "a1xc3");
  assert.equal(notationOf([31, 27], []), "32-28"); // first edition: unchanged
});

test("the daily time is shown as m:ss", () => {
  assert.equal(formatDaily(0), "0:00");
  assert.equal(formatDaily(125), "2:05");
  assert.equal(formatDaily(1800), "30:00");
  assert.equal(formatDaily(-5), "0:00");
});

test("pieceAt reads men and kings", () => {
  const board = "b".repeat(20) + ".".repeat(10) + "w".repeat(19) + "W";
  assert.deepEqual(pieceAt(board, 0), { color: "b", king: false });
  assert.deepEqual(pieceAt(board, 49), { color: "w", king: true });
  assert.equal(pieceAt(board, 25), null);
});

const legalSimple = [{ path: [31, 26], captured: [] }, { path: [31, 27], captured: [] }, { path: [32, 27], captured: [] }];
const legalJump = [{ path: [30, 21, 12], captured: [25, 17] }, { path: [30, 21, 14], captured: [25, 18] }];

test("tapping selects a movable piece, then a target, then submits exactly once", () => {
  assert.deepEqual(tap(legalSimple, [], 31), { kind: "select", prefix: [31] });
  assert.deepEqual(tap(legalSimple, [], 40), { kind: "none" });
  assert.deepEqual(nextSquares(legalSimple, [31]).sort(), [26, 27]);
  assert.deepEqual(tap(legalSimple, [31], 27), { kind: "move", path: [31, 27] });
  assert.deepEqual(tap(legalSimple, [31], 32), { kind: "select", prefix: [32] }); // another movable piece switches the selection
  assert.deepEqual(tap(legalSimple, [31], 31), { kind: "select", prefix: [] }); // tapping the selected piece again deselects
  assert.deepEqual(tap(legalSimple, [31], 5), { kind: "select", prefix: [] }); // an empty, illegal square clears it
  assert.deepEqual(tap([], [], 31), { kind: "none" }); // not my turn: no legal moves, nothing happens
});

test("multi-jump moves are entered square by square", () => {
  assert.equal(mustCapture(legalJump), true);
  assert.equal(mustCapture(legalSimple), false);
  const first = tap(legalJump, [30], 21);
  assert.deepEqual(first, { kind: "select", prefix: [30, 21] });
  assert.deepEqual(nextSquares(legalJump, [30, 21]).sort((a, b) => a - b), [12, 14]);
  assert.deepEqual([...pendingCaptures(legalJump, [30, 21])].sort((a, b) => a - b), [17, 18, 25]);
  assert.deepEqual(tap(legalJump, [30, 21], 14), { kind: "move", path: [30, 21, 14] });
  assert.equal(completedMove(legalJump, [30, 21]), null);
  assert.deepEqual(completedMove(legalJump, [30, 21, 12]), legalJump[0]);
});

test("notation and clocks", () => {
  assert.equal(notationOf([31, 27], []), "32-28");
  assert.equal(notationOf([27, 18, 9], [22, 13]), "28x19x10");
  assert.equal(formatClock(600_000), "10:00");
  assert.equal(formatClock(59_001), "1:00");
  assert.equal(formatClock(-5), "0:00");
  assert.equal(clockMs(10_000, true, 1_000, 3_500), 7_500);
  assert.equal(clockMs(10_000, false, 1_000, 3_500), 10_000);
  assert.equal(clockMs(1_000, true, 0, 5_000), 0);
});

test("moves merge by ply and a reload shows no card", () => {
  const known = [move(1), move(2)];
  assert.deepEqual(mergeMoves(known, [move(2), move(3)]).map((m) => m.ply), [1, 2, 3]);
  assert.equal(mergeMoves(known, []), known);
  assert.deepEqual(freshMoves(known, 2), []); // first load passes the current ply: nothing to show
  assert.deepEqual(freshMoves([...known, move(3)], 2).map((m) => m.ply), [3]);
  assert.deepEqual(freshMoves([move(3, false)], 2), []);
  assert.deepEqual(freshMoves([1, 2, 3, 4, 5, 6, 7].map((n) => move(n)), 0).map((m) => m.ply), [3, 6]); // a word after every 3rd move only
  assert.deepEqual(cardQueue([move(3), move(4), move(5)]).map((m) => m.ply), [4, 5]);
});

test("polling and move list", () => {
  assert.equal(pollMs("active", false), 800);
  assert.equal(pollMs("active", true), 3000);
  assert.equal(pollMs("waiting", false), 1500);
  assert.equal(pollMs("finished", false), false);
  const pairs = movePairs([move(1), move(2), move(3)]);
  assert.equal(pairs.length, 2);
  assert.equal(pairs[0].no, 1);
  assert.equal(pairs[1].black, null);
});
