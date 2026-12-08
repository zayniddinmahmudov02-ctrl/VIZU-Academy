import assert from "node:assert/strict";
import { test } from "node:test";

import { clampVc } from "../../src/features/coin/lib/checkout-vc.ts";

const vc = (over = {}) => ({ enabled: true, rate_uzs: 100, percent: 50, balance: 1000, balance_uzs: 100000, due_uzs: 100000, max_vc: 500, max_vc_uzs: 50000, limit_vc: 500, min_cash_uzs: 50000,
  selected_vc: 0, discount_uzs: 0, payable_uzs: 100000, full_payment_allowed: false, error: null, ...over });

test("the amount sent with an order never exceeds the server's maximum (half the price)", () => {
  assert.equal(clampVc(300, vc()), 300);
  assert.equal(clampVc(900, vc()), 500);
  assert.equal(clampVc(500, vc()), 500);
});

test("only whole, non-negative numbers; nothing without an enabled server preview", () => {
  assert.equal(clampVc(12.9, vc()), 12);
  assert.equal(clampVc(-4, vc()), 0);
  assert.equal(clampVc(Number.NaN, vc()), 0);
  assert.equal(clampVc(Infinity, vc()), 0);
  assert.equal(clampVc(100, undefined), 0);
  assert.equal(clampVc(100, null), 0);
  assert.equal(clampVc(100, vc({ enabled: false })), 0);
});

test("a small balance lowers the maximum below half the price", () => {
  assert.equal(clampVc(500, vc({ max_vc: 40 })), 40);
});
