// node --test tests/unit — Multilevel Modelltest final result + certificate (owner 2026-11-28 #3). The final score itself is computed by the
// backend (multilevel_scoring.final_score, tested there); the frontend only shows it, so these tests cover what the frontend owns.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { certificateScoreText } from "../../src/features/certificates/lib/certificate-score.ts";
import { part2 } from "../../src/lib/i18n/extra/part2.ts";

const NEW_KEYS = ["finalScore", "finalScoreFormula", "cefrLevel", "sumOfSkills", "finalPending", "certificateTitle", "certificateReady",
  "certificateDownload", "certificateNumber", "certificateInList", "certificateError", "certificateBELOW_B1", "certificateNOT_GRADED",
  "certificateINCOMPLETE", "certificateOTHER_RULE"];
const deUz = readFileSync(new URL("../../src/lib/i18n/translations.ts", import.meta.url), "utf8");
const block = deUz.slice(deUz.indexOf("  multilevelExam: {"), deUz.indexOf("\n  },", deUz.indexOf("  multilevelExam: {")));
const placeholders = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

test("certificate score: points out of 75 for a Modelltest, a percentage otherwise", () => {
  assert.equal(certificateScoreText({ score: 52, score_max: 75 }), "52 / 75");
  assert.equal(certificateScoreText({ score: 84 }), "84%");
  assert.equal(certificateScoreText({ score: 84, score_max: null }), "84%");
  assert.equal(certificateScoreText({ score: null, score_max: 75 }), "—");
  assert.equal(certificateScoreText({ score: 0, score_max: 75 }), "0 / 75");
});

test("every final-score / certificate text exists in uz, de, en and ru with the same placeholders", () => {
  for (const key of NEW_KEYS) {
    const [en, ru] = part2.multilevelExam[key] ?? [];
    assert.ok(en?.trim() && ru?.trim(), `en / ru missing for multilevelExam.${key}`);
    const flat = block.replace(/\s+/g, " ");
    const m = flat.match(new RegExp(`\\b${key}: \\{ de: "((?:[^"\\\\]|\\\\.)*)", uz: "((?:[^"\\\\]|\\\\.)*)",? \\}`));
    assert.ok(m, `de / uz missing for multilevelExam.${key}`);
    const [, de, uz] = m;
    assert.ok(de.trim() && uz.trim(), `de / uz empty for multilevelExam.${key}`);
    assert.equal(new Set([de, uz, en, ru].map(placeholders)).size, 1, `placeholders differ for multilevelExam.${key}`);
  }
});

test("a result below B1 is called that (no certificate), never 'not passed'", () => {
  assert.match(block, /levelNICHT_BESTANDEN: \{ de: "Unter B1", uz: "B1 dan quyi" \}/);
  assert.deepEqual(part2.multilevelExam.levelNICHT_BESTANDEN, ["Below B1", "Ниже B1"]);
  for (const reason of ["BELOW_B1", "NOT_GRADED", "INCOMPLETE", "OTHER_RULE"]) {
    assert.ok(part2.multilevelExam[`certificate${reason}`], reason);  // every backend reason has a text
  }
});
