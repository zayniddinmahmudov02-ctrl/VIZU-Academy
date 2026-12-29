import assert from "node:assert/strict";
import { test } from "node:test";

import { countdown, lastMinute } from "../../src/features/vizu-pay/lib/sale-countdown.ts";

test("days and HH:MM:SS of the time left, never below zero", () => {
  assert.deepEqual(countdown((3 * 86400 + 12 * 3600 + 4 * 60 + 9) * 1000 + 999), { days: 3, clock: "12:04:09" });
  assert.deepEqual(countdown(59_000), { days: 0, clock: "00:00:59" });
  assert.deepEqual(countdown(0), { days: 0, clock: "00:00:00" });
  assert.deepEqual(countdown(-5000), { days: 0, clock: "00:00:00" });
});

test("the last valid minute is shown in Tashkent time, whatever the device's zone", () => {
  assert.equal(lastMinute("2027-01-02T00:00:00+05:00"), "01.01.2027, 23:59");
  assert.equal(lastMinute("2027-01-01T19:00:00+00:00"), "01.01.2027, 23:59");
  assert.equal(lastMinute("bald"), "");
});
