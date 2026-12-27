import assert from "node:assert/strict";
import { test } from "node:test";

import { keyBytes, LATER_MS, reminderMode, sameKey, shouldOffer, snoozed } from "../../src/features/reminders/utils/support.ts";

const env = { nativeAndroid: false, nativePlugin: false, os: "desktop", standalone: false, webPush: true };
const NOW = 1_800_000_000_000;
const offer = { mode: "web", permission: "default", deviceOn: false, turnedOff: false, laterAt: null, serverReady: true, now: NOW };

test("how this device can be reminded", () => {
  assert.equal(reminderMode(env), "web");
  assert.equal(reminderMode({ ...env, nativeAndroid: true, nativePlugin: true, webPush: false }), "app");
  assert.equal(reminderMode({ ...env, nativeAndroid: true, webPush: false }), "app-outdated");
  assert.equal(reminderMode({ ...env, os: "ios", webPush: false }), "ios-install");
  assert.equal(reminderMode({ ...env, os: "ios", standalone: true }), "web");
  assert.equal(reminderMode({ ...env, webPush: false }), "unsupported");
});

test("Keyinroq brings the offer back after three days", () => {
  assert.equal(snoozed(null, NOW), false);
  assert.equal(snoozed(String(NOW - LATER_MS + 1000), NOW), true);
  assert.equal(snoozed(String(NOW - LATER_MS), NOW), false);
  assert.equal(snoozed("abc", NOW), false);
});

test("when the dashboard offers reminders", () => {
  assert.equal(shouldOffer(offer), true);
  assert.equal(shouldOffer({ ...offer, permission: "granted" }), true); // allowed, but this account has no subscription yet
  assert.equal(shouldOffer({ ...offer, permission: "denied" }), false);
  assert.equal(shouldOffer({ ...offer, deviceOn: true }), false);
  assert.equal(shouldOffer({ ...offer, turnedOff: true }), false);
  assert.equal(shouldOffer({ ...offer, laterAt: String(NOW - 1000) }), false);
  assert.equal(shouldOffer({ ...offer, serverReady: false }), false);
  assert.equal(shouldOffer({ ...offer, mode: "app", permission: "prompt", serverReady: false }), true);
  assert.equal(shouldOffer({ ...offer, mode: "ios-install" }), true);
  assert.equal(shouldOffer({ ...offer, mode: "app-outdated" }), false);
  assert.equal(shouldOffer({ ...offer, mode: "unsupported" }), false);
});

test("the VAPID key is turned into the bytes the browser wants", () => {
  const bytes = keyBytes("BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8");
  assert.equal(bytes.length, 65);
  assert.equal(bytes[0], 4);
  assert.equal(sameKey(bytes.buffer, "BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8"), true);
  assert.equal(sameKey(bytes.buffer, "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"), false);
  assert.equal(sameKey(null, "x"), true);
});
