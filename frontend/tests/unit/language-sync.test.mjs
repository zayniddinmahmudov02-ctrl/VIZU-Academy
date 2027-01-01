import assert from "node:assert/strict";
import { test } from "node:test";

import { languageToAdopt, languageToSave } from "../../src/lib/i18n/language-sync.ts";

test("a device without a choice takes over Russian / English / Turkish from the account, never uz or de", () => {
  for (const saved of ["ru", "en", "tr"]) assert.equal(languageToAdopt(false, saved), saved);
  for (const saved of ["uz", "de", "fr", ""]) assert.equal(languageToAdopt(false, saved), null);
});

test("a choice made on the device wins over the account", () => {
  assert.equal(languageToAdopt(true, "ru"), null);
});

test("the account is updated only when it differs from the language in use", () => {
  assert.equal(languageToSave("tr", "uz"), "tr");
  assert.equal(languageToSave("uz", "uz"), null);
});
