import assert from "node:assert/strict";
import { test } from "node:test";

import {
  cleanCode,
  composePhone,
  formatCountdown,
  secondsUntil,
  verificationErrorKey,
} from "../../src/features/verification/utils/verification-utils.ts";

test("composePhone builds E.164 from the selector and the typed number", () => {
  assert.equal(composePhone("998", "90 123 45 67"), "+998901234567");
  assert.equal(composePhone("998", "(90) 123-45-67"), "+998901234567");
  assert.equal(composePhone("998", "090 123 45 67"), "+998901234567"); // a leading 0 is dropped
  assert.equal(composePhone("998", "998901234567"), "+998901234567"); // country code typed again
  assert.equal(composePhone("49", "151 2345 6789"), "+4915123456789");
});

test("composePhone accepts a full international number and refuses nonsense", () => {
  assert.equal(composePhone("998", "+49 151 2345 6789"), "+4915123456789");
  assert.equal(composePhone("998", ""), null);
  assert.equal(composePhone("998", "12"), null);
  assert.equal(composePhone("998", "abc"), null);
  assert.equal(composePhone("998", "+0123456789"), null);
});

test("cleanCode keeps at most six digits", () => {
  assert.equal(cleanCode("12 34-56 78"), "123456");
  assert.equal(cleanCode("abc"), "");
  assert.equal(cleanCode("１２３"), "");
});

test("secondsUntil and formatCountdown", () => {
  const now = Date.parse("2026-12-10T10:00:00Z");
  assert.equal(secondsUntil("2026-12-10T10:01:00Z", now), 60);
  assert.equal(secondsUntil("2026-12-10T09:59:00Z", now), 0);
  assert.equal(secondsUntil(null, now), 0);
  assert.equal(secondsUntil("garbage", now), 0);
  assert.equal(formatCountdown(245), "4:05");
  assert.equal(formatCountdown(-3), "0:00");
});

test("API error codes map to Uzbek-text keys, unknown ones to the generic message", () => {
  const err = (message) => ({ response: { data: { message } } });
  assert.equal(verificationErrorKey(err("CODE_INVALID")), "verify.errCodeInvalid");
  assert.equal(verificationErrorKey(err("CODE_EXPIRED")), "verify.errCodeExpired");
  assert.equal(verificationErrorKey(err("RESEND_COOLDOWN")), "verify.errCooldown");
  assert.equal(verificationErrorKey(err("PHONE_ALREADY_VERIFIED")), "verify.errPhoneTaken");
  assert.equal(verificationErrorKey(err("SOMETHING_NEW: details")), "verify.errGeneric");
  assert.equal(verificationErrorKey(err("CODE_INVALID: with text")), "verify.errCodeInvalid");
  assert.equal(verificationErrorKey(new Error("network")), "verify.errGeneric");
  assert.equal(verificationErrorKey(undefined), "verify.errGeneric");
});
