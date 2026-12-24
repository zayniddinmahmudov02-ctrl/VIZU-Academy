import assert from "node:assert/strict";
import { test } from "node:test";

import { SECTION_MAX, layoutRoad, wegColor, wegSheets } from "../../src/features/lms/weg.ts";

test("A1 has no Frage des Themas, A2-C1 get it right after Wortschatz", () => {
  assert.deepEqual(wegSheets("A1"), ["video", "wortschatz", "grammatik", "lesen", "hoeren", "schreiben", "sprechen", "natijalar"]);
  for (const level of ["A2", "B1", "B2", "C1"]) {
    const s = wegSheets(level);
    assert.equal(s.length, 9);
    assert.equal(s[s.indexOf("wortschatz") + 1], "frage");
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
  const { levels, dots } = layoutRoad(3500, [14, 14, 20, 30, 22], at);
  assert.deepEqual(dots.map((d) => d.length), [14, 14, 20, 30, 22]);
  assert.equal(levels.length, 5);
  const flat = dots.flat().map((p) => p.x);
  assert.deepEqual([...flat].sort((a, b) => a - b), flat);
  assert.ok(flat[0] > levels[0].x && flat.at(-1) <= 3500 * 0.97);
  for (let i = 1; i < 5; i++) assert.ok(levels[i].x > dots[i - 1].at(-1).x);
});
