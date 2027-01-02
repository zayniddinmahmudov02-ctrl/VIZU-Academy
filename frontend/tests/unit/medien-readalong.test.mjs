import assert from "node:assert/strict";
import { test } from "node:test";

import { chapterAt, clockText, highlight, readLines, wordAt, wordAtPoint } from "../../src/features/medien/lib/readalong.ts";

// [page, line, x, y, w, h, startMs, endMs]
const words = [
  [8, 1, 1000, 1000, 1000, 200, 500, 900],
  [8, 1, 2200, 1000, 1000, 200, 900, 1300],
  [8, 2, 1000, 1300, 2000, 200, 1500, 2500],
  [9, 3, 1000, 1000, 1000, 200, 3000, 3400],
];

test("the word of a moment: none before the first, the last spoken one in a pause", () => {
  assert.equal(wordAt(words, 100), -1);
  assert.equal(wordAt(words, 500), 0);
  assert.equal(wordAt(words, 1400), 1);
  assert.equal(wordAt(words, 99_000), 3);
  assert.equal(chapterAt([{ title: "a", start_ms: 0, page: 1 }, { title: "b", start_ms: 2000, page: 9 }], 2000), 1);
});

test("the mark grows along the line with the voice and starts again on the next line", () => {
  assert.equal(highlight(words, 0), null);
  const half = highlight(words, 1100); // half of the second word
  assert.deepEqual(half.line, { left: 10, top: 10, width: 17, height: 2 });
  assert.deepEqual(half.word, { left: 22, top: 10, width: 10, height: 2 });
  assert.deepEqual(highlight(words, 2000).line, { left: 10, top: 13, width: 10, height: 2 });
  assert.equal(highlight(words, 3100).page, 9);
});

test("the lines read before the current one stay marked, on the same page only", () => {
  assert.equal(highlight(words, 1100).first, 0);
  assert.deepEqual(readLines(words, 0), []);
  assert.deepEqual(readLines(words, highlight(words, 2000).first), [{ left: 10, top: 10, width: 22, height: 2 }]);
  assert.deepEqual(readLines(words, highlight(words, 3100).first), []); // a new page starts clean
  assert.deepEqual(readLines(words, -1), []);
});

test("a tap means the word under it or the nearest of its line, nothing away from the text", () => {
  assert.equal(wordAtPoint(words, 8, 2500, 1100), 1);
  assert.equal(wordAtPoint(words, 8, 3400, 1100), 1); // just right of the line
  assert.equal(wordAtPoint(words, 8, 1500, 1400), 2);
  assert.equal(wordAtPoint(words, 8, 1500, 5000), -1);
  assert.equal(wordAtPoint(words, 8, 9000, 1100), -1);
  assert.equal(wordAtPoint(words, 7, 1500, 1100), -1);
  assert.equal(clockText(125_400), "2:05");
});
