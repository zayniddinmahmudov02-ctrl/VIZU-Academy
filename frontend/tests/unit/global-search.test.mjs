// node --test tests/unit  (Node >= 22.18 runs the .ts module directly)
import assert from "node:assert/strict";
import { test } from "node:test";

import { matchesSearch, normalizeSearch, SEARCH_SECTIONS } from "../../src/features/search/search-index.ts";

const pages = (q) => SEARCH_SECTIONS.filter((s) => matchesSearch(q, s.title, s.keywords)).map((s) => s.href);

test("accents, apostrophes and case do not matter", () => {
  assert.equal(normalizeSearch("  Lug‘at  "), "lugat");
  assert.equal(normalizeSearch("Lug'at"), "lugat");
  assert.equal(normalizeSearch("WÖRTERBUCH Straße"), "worterbuch strasse");
});

test("every word of the query must occur; one letter only starts a word", () => {
  assert.ok(matchesSearch("tag guten", "Guten Tag"));
  assert.ok(!matchesSearch("guten abend", "Guten Tag"));
  assert.ok(matchesSearch("g", "Guten Tag"));
  assert.ok(!matchesSearch("u", "Guten Tag"));
  assert.ok(!matchesSearch("   ", "Guten Tag"));
});

test("a page is found in all four languages", () => {
  for (const q of ["lug'at", "Wörterbuch", "woerterbuch", "dictionary", "словарь"]) assert.ok(pages(q).includes("/woerterbuch"), q);
  for (const q of ["kutubxona", "Bibliothek", "library", "библиотека"]) assert.ok(pages(q).includes("/medien/bibliothek"), q);
  assert.deepEqual(pages("qwertz"), []);
});

test("every page has a name and an address of its own", () => {
  assert.equal(new Set(SEARCH_SECTIONS.map((s) => s.href)).size, SEARCH_SECTIONS.length);
  for (const s of SEARCH_SECTIONS) assert.ok(s.title || s.titleKey, s.href);
});
