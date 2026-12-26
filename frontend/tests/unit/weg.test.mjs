import assert from "node:assert/strict";
import { test } from "node:test";

import { SECTION_MAX, isClassicOff, layoutRoad, unitHref, wegColor, wegSheets, wegUnits } from "../../src/features/lms/weg.ts";

test("the classic /lektion pages (old edition) are off for A1, A2 and B1 only", () => {
  assert.deepEqual(["A1", "a2", "B1", "B2", "C1", "", null, undefined].map(isClassicOff), [true, true, true, false, false, false, false, false]);
});

test("a Wiederholung after every third lesson and the closing test after the last one, as in the books", () => {
  const after = (level) => wegUnits(level).map((u) => `${u.id}:${u.from}-${u.after}`);
  assert.deepEqual(after("A1"), ["W1:1-3", "W2:4-6", "W3:7-9", "W4:10-12", "Y:1-14"]);
  assert.deepEqual(after("a2"), after("A1"));
  assert.deepEqual(after("B1"), ["W1:1-3", "W2:4-6", "W3:7-9", "W4:10-12", "W5:13-15", "W6:16-18", "Y:1-20"]);
  assert.deepEqual(after("B2").slice(-2), ["W10:28-30", "Y:1-30"]);
  assert.equal(wegUnits("B2").length, 11);
  // the B2 closing test is the Modelltest of lesson 30 (its Lesen sheet), the other tests are Wiederholung sheets
  assert.equal(unitHref("x", wegUnits("B2").at(-1)), "/weg/x?sheet=lesen");
  assert.equal(unitHref("x", wegUnits("B2").at(-2)), "/weg/x?sheet=wiederholung");
  assert.equal(unitHref("x", wegUnits("B1").at(-1)), "/weg/x?sheet=wiederholung");
  assert.deepEqual(after("C1").slice(-2), ["W7:19-21", "Y:1-22"]);
  assert.deepEqual(wegUnits(null), []);
});

test("A1 has no Frage des Themas, A2-C1 get it after Wortschatz and its test", () => {
  assert.deepEqual(wegSheets("A1"), ["video", "wortschatz", "wtest", "grammatik", "lesen", "hoeren", "schreiben", "sprechen", "natijalar"]);
  for (const level of ["A2", "B1", "B2", "C1"]) {
    const s = wegSheets(level);
    assert.equal(s.length, 10);
    assert.deepEqual(s.slice(1, 4), ["wortschatz", "wtest", "frage"]);
  }
});

test("points add up to the owner's 100", () => {
  assert.equal(Object.values(SECTION_MAX).reduce((a, b) => a + b, 0), 100);
});

test("level colours of the design", () => {
  assert.equal(wegColor("a1"), "#1565d8");
  assert.equal(wegColor("B2"), "#800f2f");
  assert.equal(wegColor(null), "#1565d8");
});

test("layoutRoad gives one dot per lesson, in order, inside the road", () => {
  const at = (d) => ({ x: d, y: 0 });
  const { start, levels, dots } = layoutRoad(3500, [14, 14, 20, 30, 22], at);
  assert.deepEqual(dots.map((d) => d.length), [14, 14, 20, 30, 22]);
  assert.equal(levels.length, 5);
  const flat = dots.flat().map((p) => p.x);
  assert.deepEqual([...flat].sort((a, b) => a - b), flat);
  assert.ok(flat[0] > start.x && flat.at(-1) <= 3500 * 0.97);
  // every level's circle stands after its own lessons and before the next level's
  for (let i = 0; i < 5; i++) assert.ok(levels[i].x > dots[i].at(-1).x && (i === 4 || levels[i].x < dots[i + 1][0].x));
  assert.ok(Math.abs(levels[4].x - 3500 * 0.97) < 1e-6);
});
