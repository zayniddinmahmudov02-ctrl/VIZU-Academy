// node --test tests/unit  (Node >= 22.18 runs the .ts module directly)
import assert from "node:assert/strict";
import { test } from "node:test";

import { placeTile, sentenceOf, usedTiles } from "../../src/features/lessons/utils/word-order.ts";

const tiles = [["1", "zu"], ["2", "Ich"], ["3", "zu Hause"], ["4", "die"], ["5", "die"], ["6", "bleibe,"]].map(([id, text]) => ({ id, text }));

test("the used tiles are read back from the sentence", () => {
  assert.deepEqual(usedTiles("Ich bleibe, zu Hause", tiles), ["2", "6", "3"]);
  assert.deepEqual(usedTiles("die zu die", tiles).length, 3);
  assert.equal(new Set(usedTiles("die zu die", tiles)).size, 3);
  assert.deepEqual(usedTiles("", tiles), []);
  assert.deepEqual(usedTiles("Ich gehe", tiles), []);
});

test("sentence and tiles agree after moving", () => {
  assert.equal(sentenceOf(["2", "6", "3"], tiles), "Ich bleibe, zu Hause");
  assert.deepEqual(placeTile(["2", "6"], "3", 2), ["2", "6", "3"]);
  assert.deepEqual(placeTile(["2", "6", "3"], "3", 0), ["3", "2", "6"]);
  assert.deepEqual(placeTile(["2", "6", "3"], "2", 3), ["6", "3", "2"]);
  assert.deepEqual(placeTile(["2", "6", "3"], "2", 2), ["6", "2", "3"]);
});
