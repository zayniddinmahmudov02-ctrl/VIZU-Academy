import assert from "node:assert/strict";
import { test } from "node:test";

import { accentColor, backgroundCss, backgroundTone, cosmeticEffect, frameStyle } from "../../src/features/coin/lib/cosmetics.ts";

test("a solid and a gradient background become CSS", () => {
  assert.equal(backgroundCss({ kind: "solid", colors: ["#0b1f4d"], angle: 135, tone: "dark" }), "#0b1f4d");
  assert.equal(backgroundCss({ kind: "gradient", colors: ["#1d4ed8", "#1e3a8a"], angle: 160, tone: "dark" }), "linear-gradient(160deg, #1d4ed8, #1e3a8a)");
  assert.equal(backgroundTone({ kind: "gradient", colors: ["#f8fafc", "#e2e8f0"], tone: "light" }), "light");
});

test("raw CSS, bad colours and wrong shapes are refused", () => {
  assert.equal(backgroundCss({ kind: "solid", colors: ["red; background:url(x)"] }), null);
  assert.equal(backgroundCss({ kind: "gradient", colors: ["#000", "#111", "#222", "#333"] }), null);
  assert.equal(backgroundCss({ kind: "ring", colors: ["#000", "#fff"] }), null);
  assert.equal(backgroundCss(null), null);
  assert.equal(frameStyle({ kind: "ring", colors: ["javascript:alert(1)", "#fff"] }), null);
  assert.equal(frameStyle({ kind: "solid", colors: ["#000"] }), null);
});

test("a frame ring is bounded and may glow", () => {
  const frame = frameStyle({ kind: "ring", colors: ["#fde68a", "#d4a017"], width: 99, glow: true });
  assert.equal(frame.padding, 8);
  assert.match(frame.background, /^conic-gradient\(#fde68a, #d4a017, #fde68a\)$/);
  assert.ok(frame.boxShadow);
  assert.equal(frameStyle({ kind: "ring", colors: ["#60a5fa", "#2563eb"], width: 4 }).boxShadow, undefined);
});

test("the name on a white card takes a readable colour of the item", () => {
  assert.equal(accentColor({ kind: "ring", colors: ["#fb7185", "#9f1239", "#4c0519"] }), "#9f1239");
  assert.equal(accentColor({ kind: "ring", colors: ["#ecfeff", "#a5f3fc", "#0369a1"] }), "#0369a1");
  assert.equal(accentColor({ kind: "solid", colors: ["red"] }), null);
});

test("only the two known effects are drawn", () => {
  assert.equal(cosmeticEffect({ kind: "gradient", colors: ["#000"], effect: "diamond" }), "diamond");
  assert.equal(cosmeticEffect({ kind: "gradient", colors: ["#000"], effect: "x y" }), null);
  assert.equal(cosmeticEffect(null), null);
});
