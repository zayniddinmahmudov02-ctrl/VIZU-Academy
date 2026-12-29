import assert from "node:assert/strict";
import { test } from "node:test";

import { part1 } from "../../src/lib/i18n/extra/part1.ts";
import { part2 } from "../../src/lib/i18n/extra/part2.ts";
import { part3 } from "../../src/lib/i18n/extra/part3.ts";
import { part4 } from "../../src/lib/i18n/extra/part4.ts";
import { part5 } from "../../src/lib/i18n/extra/part5.ts";
import { part6 } from "../../src/lib/i18n/extra/part6.ts";
import { part7 } from "../../src/lib/i18n/extra/part7.ts";
import { part8 } from "../../src/lib/i18n/extra/part8.ts";
import { part9 } from "../../src/lib/i18n/extra/part9.ts";
import { part10 } from "../../src/lib/i18n/extra/part10.ts";
import { part13 } from "../../src/lib/i18n/extra/part13.ts";
import { part14 } from "../../src/lib/i18n/extra/part14.ts";
import { part16 } from "../../src/lib/i18n/extra/part16.ts";
import { part17 } from "../../src/lib/i18n/extra/part17.ts";
import { saleTranslations } from "../../src/lib/i18n/sale-translations.ts";
import { reminderTranslations } from "../../src/lib/i18n/reminder-translations.ts";
import { onlineTranslations } from "../../src/lib/i18n/online-translations.ts";

const parts = [part1, part2, part3, part4, part5, part6, part7, part8, part9, part10, part13, part14, part16, part17];
const placeholders = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

test("every English / Russian text is filled and both use the same {placeholders}", () => {
  let n = 0;
  for (const part of parts) {
    for (const [ns, entries] of Object.entries(part)) {
      for (const [key, [en, ru]] of Object.entries(entries)) {
        n++;
        assert.ok(en.trim() && ru.trim(), `${ns}.${key} empty`);
        assert.equal(placeholders(en), placeholders(ru), `${ns}.${key} placeholders differ`);
      }
    }
  }
  assert.ok(n > 1700, `only ${n} translated keys`);
});

test("no namespace is split across two files", () => {
  const seen = new Map();
  for (const [i, part] of parts.entries()) {
    for (const ns of Object.keys(part)) {
      assert.ok(!seen.has(ns), `${ns} in part${seen.get(ns) + 1} and part${i + 1}`);
      seen.set(ns, i);
    }
  }
});

test("every Online Kurslar text exists in uz, de, en and ru with the same {placeholders}", () => {
  assert.deepEqual(Object.keys(part13.online).sort(), Object.keys(onlineTranslations).sort());
  for (const [key, value] of Object.entries(onlineTranslations)) {
    for (const text of [value.uz, ...part13.online[key]]) assert.equal(placeholders(text), placeholders(value.de), key);
  }
});

test("sidebar purchase label per language", () => {
  assert.deepEqual(part1.sidebar.angebote, ["Purchase", "Покупка"]);
});

test("every reminder text exists in uz, de, en and ru with the same {placeholders}", () => {
  assert.deepEqual(Object.keys(part16.reminders).sort(), Object.keys(reminderTranslations).sort());
  for (const [key, value] of Object.entries(reminderTranslations)) {
    for (const text of [value.uz, ...part16.reminders[key]]) assert.equal(placeholders(text), placeholders(value.de), key);
  }
});

test("every sale text exists in uz, de, en and ru with the same {placeholders}", () => {
  assert.deepEqual(Object.keys(part17.sale).sort(), Object.keys(saleTranslations).sort());
  for (const [key, value] of Object.entries(saleTranslations)) {
    for (const text of [value.uz, ...part17.sale[key]]) assert.equal(placeholders(text), placeholders(value.de), key);
  }
});
