import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import ts from "typescript";

import { panelDictionary } from "../../src/lib/i18n/panel/index.ts";
import { fillTemplate, translatePanel } from "../../src/lib/i18n/panel-text.ts";

const SRC = fileURLToPath(new URL("../../src", import.meta.url));

/** Every literal first argument of a tx(…) call in the app. */
function sourcesInCode() {
  const found = new Map();
  for (const name of readdirSync(SRC, { recursive: true })) {
    if (!/\.tsx?$/.test(name)) continue;
    const text = readFileSync(join(SRC, name), "utf8");
    if (!text.includes("lib/i18n/tx\"")) continue;
    const file = ts.createSourceFile(name, text, ts.ScriptTarget.Latest, true, name.endsWith("x") ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
    const visit = (node) => {
      if (ts.isCallExpression(node) && ts.isIdentifier(node.expression) && node.expression.text === "tx") {
        const first = node.arguments[0];
        if (first && ts.isStringLiteralLike(first)) found.set(first.text, name);
      }
      ts.forEachChild(node, visit);
    };
    visit(file);
  }
  return found;
}

const slots = (text) => [...new Set(text.match(/\{\d+\}/g) ?? [])].sort().join();

test("every panel text in the code has a dictionary entry", () => {
  const sources = sourcesInCode();
  assert.ok(sources.size > 3000, `found only ${sources.size} tx() texts`);
  const missing = [...sources].filter(([source]) => !panelDictionary[source]);
  assert.deepEqual(missing.slice(0, 20), [], `${missing.length} texts without translation`);
});

test("every entry has uz, ru, en, tr and uses only the source's placeholders", () => {
  const problems = [];
  for (const [source, entry] of Object.entries(panelDictionary)) {
    const allowed = new Set(source.match(/\{\d+\}/g) ?? []);
    entry.forEach((text, column) => {
      if (column < 4 && !text.trim()) problems.push([source, column, "empty"]);
      if (text && (text.match(/\{\d+\}/g) ?? []).some((slot) => !allowed.has(slot))) problems.push([source, column, "unknown placeholder"]);
    });
    // Uzbek, Russian and English keep every value
    for (const column of [0, 1, 2]) if (slots(entry[column]) !== slots(source)) problems.push([source, column, "placeholder lost"]);
  }
  assert.deepEqual(problems.slice(0, 20), [], `${problems.length} problems`);
});

test("translatePanel: German shows the source, unknown texts stay", () => {
  const dictionary = { Speichern: ["Saqlash", "Сохранить", "Save", "Kaydet"], Holat: ["Holat", "Статус", "Status", "Durum", "Status"] };
  assert.equal(translatePanel(dictionary, "uz", "Speichern"), "Saqlash");
  assert.equal(translatePanel(dictionary, "tr", "Speichern"), "Kaydet");
  assert.equal(translatePanel(dictionary, "de", "Speichern"), "Speichern");
  assert.equal(translatePanel(dictionary, "de", "Holat"), "Status");
  assert.equal(translatePanel(dictionary, "ru", "Unbekannt"), "Unbekannt");
});

test("fillTemplate fills numbered values like React renders them", () => {
  assert.equal(fillTemplate("{0} von {1}{2}{3}", [1, 2, null, false]), "1 von 2");
});
