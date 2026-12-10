import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { verificationTranslations } from "../../src/lib/i18n/verification-translations.ts";
import { part15 } from "../../src/lib/i18n/extra/part15.ts";
import { verificationErrorKey } from "../../src/features/verification/utils/verification-utils.ts";
import { getAuthErrorKey } from "../../src/features/auth/utils/get-error-message.ts";

const SRC = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "src");
const read = (rel) => readFileSync(join(SRC, rel), "utf8");

test("every verify text exists in uz, de, en and ru", () => {
  const keys = Object.keys(verificationTranslations);
  const extra = part15.verify;
  assert.deepEqual(Object.keys(extra).sort(), keys.slice().sort());
  for (const key of keys) {
    assert.ok(verificationTranslations[key].uz.trim(), `uz ${key}`);
    assert.ok(verificationTranslations[key].de.trim(), `de ${key}`);
    assert.ok(extra[key][0].trim() && extra[key][1].trim(), `en/ru ${key}`);
    // placeholders must survive in every language
    const holders = (verificationTranslations[key].de.match(/\{\w+\}/g) ?? []).sort().join();
    assert.equal((verificationTranslations[key].uz.match(/\{\w+\}/g) ?? []).sort().join(), holders, `uz placeholders ${key}`);
    assert.equal((extra[key][0].match(/\{\w+\}/g) ?? []).sort().join(), holders, `en placeholders ${key}`);
    assert.equal((extra[key][1].match(/\{\w+\}/g) ?? []).sort().join(), holders, `ru placeholders ${key}`);
  }
});

test("all four route guards send an unverified account to /verify-phone", () => {
  for (const file of [
    "components/auth/auth-guard.tsx",
    "components/admin/admin-guard.tsx",
    "components/teacher/teacher-guard.tsx",
    "features/video-rooms/components/meeting-guard.tsx",
  ]) {
    const text = read(file);
    assert.match(text, /phoneVerificationRequired/, file);
    assert.match(text, /router\.replace\("\/verify-phone"\)/, file);
  }
});

test("the verify page is not behind AuthGuard (no redirect loop)", () => {
  assert.ok(!existsSync(join(SRC, "app", "(dashboard)", "verify-phone")));
  assert.ok(existsSync(join(SRC, "app", "(verify)", "verify-phone", "page.tsx")));
  const layout = read("app/(verify)/layout.tsx");
  assert.ok(!layout.includes("<AuthGuard") && !layout.includes("auth-guard"));
});

test("the axios client reacts to the structured 403 once and never on the verification page itself", () => {
  const api = read("services/api.ts");
  assert.match(api, /PHONE_VERIFICATION_REQUIRED/);
  assert.match(api, /path === VERIFY_PATH/);
});

test("registration and sign-in error codes map to translated texts", () => {
  const err = (message) => ({ response: { data: { message } } });
  assert.equal(getAuthErrorKey(err("PHONE_REQUIRED"), "x"), "verify.errPhoneRequired");
  assert.equal(getAuthErrorKey(err("PHONE_INVALID"), "x"), "verify.errPhoneInvalid");
  assert.equal(getAuthErrorKey(err("PHONE_VERIFICATION_REQUIRED"), "x"), "verify.errVerificationRequired");
  assert.equal(verificationErrorKey(err("SMS_SEND_FAILED")), "verify.errSmsFailed");
  for (const key of ["errPhoneRequired", "errVerificationRequired"]) assert.ok(key in verificationTranslations);
});
