// node --test tests/unit  (Node >= 22.18 runs the .ts module directly)
import assert from "node:assert/strict";
import { test } from "node:test";

import { telegramSignInPath } from "../../src/features/mobile-app/utils/app-link.ts";

const SITE = "https://vizu-deutsch.com";
const CODE = "Ab3_-".repeat(9);

test("the bot's sign-in address opens its page in the app", () => {
  assert.equal(telegramSignInPath(`${SITE}/login/telegram#${CODE}`, SITE), `/login/telegram#${CODE}`);
});

test("nothing else from outside steers the app", () => {
  for (const url of [`https://evil.example/login/telegram#${CODE}`, `${SITE}/settings#${CODE}`, `${SITE}/login/telegram`,
                     `${SITE}/login/telegram#short`, `${SITE}/login/telegram#${CODE}/../x`, `http://vizu-deutsch.com/login/telegram#${CODE}`,
                     "not a url", "", undefined]) {
    assert.equal(telegramSignInPath(url, SITE), null, String(url));
  }
});
