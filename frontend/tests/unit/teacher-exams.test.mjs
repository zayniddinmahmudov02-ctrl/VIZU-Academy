// node --test tests/unit  (Node >= 22.18 runs the .ts modules directly)
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import {
  attemptHref, convertedFor, evaluationBody, formatPercent, formatPoints, formatScore, initialPoints, parsePoints, parseServerError, pointsProblem,
  resultLabel, SPEAKING_RAW_MAX, SPEAKING_TEILE, speakingRaw, STATUS_TONE,
} from "../../src/features/teacher/exams/lib.ts";
import { teacherExamTranslations } from "../../src/lib/i18n/exam-translations.ts";

// the official Speaking table (raw 0, 0.5 … 21 → 0 … 75), as the server holds it
const OFFICIAL = [0, 10, 11, 13, 15, 17, 19, 21, 23, 24, 26, 27, 29, 30, 32, 33, 35, 37, 38, 39, 40, 42, 43, 45, 46, 47, 49, 50, 51, 52, 54,
  56, 57, 59, 61, 63, 64, 65, 67, 69, 71, 73, 75];
const full = (a, b, c, d) => ({ "1.1": a, "1.2": b, "2": c, "3": d });

test("the Sprechen scheme is 5 / 5 / 5 / 6 = 21", () => {
  assert.deepEqual(SPEAKING_TEILE.map((t) => t.key), ["1.1", "1.2", "2", "3"]);
  assert.deepEqual(SPEAKING_TEILE.map((t) => t.max), [5, 5, 5, 6]);
  assert.equal(SPEAKING_TEILE.reduce((n, t) => n + t.max, 0), SPEAKING_RAW_MAX);
  assert.equal(SPEAKING_RAW_MAX, 21);
});

test("points are checked per Teil: 0 … max in steps of 0.5", () => {
  assert.equal(pointsProblem("0", 5), null);
  assert.equal(pointsProblem("5", 5), null);
  assert.equal(pointsProblem("4,5", 5), null); // a decimal comma is fine
  assert.equal(pointsProblem("6", 6), null); // Teil 3 allows 6
  assert.equal(pointsProblem("6", 5), "ABOVE_MAX");
  assert.equal(pointsProblem("5.5", 5), "ABOVE_MAX");
  assert.equal(pointsProblem("-1", 5), "NEGATIVE");
  assert.equal(pointsProblem("2.3", 5), "STEP");
  assert.equal(pointsProblem("2.75", 5), "STEP");
  assert.equal(pointsProblem("", 5), "EMPTY");
  assert.equal(pointsProblem("  ", 5), "EMPTY");
  assert.equal(pointsProblem("abc", 5), "INVALID");
  assert.equal(pointsProblem("1e2", 5), "INVALID");
  assert.equal(parsePoints("3,5"), 3.5);
  assert.equal(parsePoints("x"), null);
});

test("the raw total needs all four Teile and never counts a missing one as 0", () => {
  assert.equal(speakingRaw(full("5", "5", "5", "6")), 21);
  assert.equal(speakingRaw(full("4", "3.5", "5", "5.5")), 18);
  assert.equal(speakingRaw(full("0", "0", "0", "0")), 0);
  assert.equal(speakingRaw(full("5", "5", "5", "")), null);
  assert.equal(speakingRaw(full("5", "5", "5", "7")), null); // Teil 3 is 0–6
  assert.equal(speakingRaw({ "1.1": "1", "1.2": "1", "2": "1" }), null);
});

test("the conversion preview reads the official table by raw x 2", () => {
  assert.equal(OFFICIAL.length, 43);
  assert.equal(convertedFor(0, OFFICIAL), 0);
  assert.equal(convertedFor(21, OFFICIAL), 75);
  assert.equal(convertedFor(18, OFFICIAL), 64);
  assert.equal(convertedFor(18.5, OFFICIAL), 65);
  assert.equal(convertedFor(null, OFFICIAL), null);
  assert.equal(convertedFor(10, null), null);
  assert.equal(convertedFor(30, OFFICIAL), null); // beyond the table
});

test("the form starts with the points of an evaluation in the Teil scheme only", () => {
  const teile = [{ key: "1.1", score: 4 }, { key: "1.2", score: 3.5 }, { key: "2", score: null }, { key: "3", score: 5.5 }];
  assert.deepEqual(initialPoints(teile, "TEIL_V2"), { "1.1": "4", "1.2": "3.5", "2": "", "3": "5.5" });
  assert.deepEqual(initialPoints(teile, null), { "1.1": "", "1.2": "", "2": "", "3": "" }); // a former structure is never copied into the new Teile
  assert.deepEqual(initialPoints([], "TEIL_V2"), { "1.1": "", "1.2": "", "2": "", "3": "" });
});

test("the request body carries numbers and only the notes that were written", () => {
  const body = evaluationBody({ "1.1": "4,5", "1.2": "3", "2": "5", "3": "6" }, "  Gut  ", { "1.1": " klar ", "2": "   ", "3": "" });
  assert.deepEqual(body, { points: { "1.1": 4.5, "1.2": 3, "2": 5, "3": 6 }, feedback: "Gut", teil_feedback: { "1.1": "klar" } });
  assert.deepEqual(evaluationBody({ "1.1": "0", "1.2": "0", "2": "0", "3": "0" }, "", {}), { points: { "1.1": 0, "1.2": 0, "2": 0, "3": 0 }, feedback: null, teil_feedback: null });
});

test("server error texts are split into code and Teil", () => {
  assert.deepEqual(parseServerError("TEIL_ABOVE_MAX:1.1 — Teil 1.1 allows 0–5 in steps of 0.5"), { code: "TEIL_ABOVE_MAX", teil: "1.1" });
  assert.deepEqual(parseServerError("TEIL_MISSING:3"), { code: "TEIL_MISSING", teil: "3" });
  assert.deepEqual(parseServerError("ALREADY_EVALUATED_BY_OTHER"), { code: "ALREADY_EVALUATED_BY_OTHER", teil: undefined });
  assert.deepEqual(parseServerError("FEEDBACK_TOO_LONG: at most 4000 characters"), { code: "FEEDBACK_TOO_LONG", teil: undefined });
  assert.equal(parseServerError(""), null);
  assert.equal(parseServerError(null), null);
  assert.equal(parseServerError("not a code"), null);
});

test("a value that is not available is a dash, never 0", () => {
  assert.equal(formatPoints(null), "—");
  assert.equal(formatPoints(undefined), "—");
  assert.equal(formatPoints(0), "0");
  assert.equal(formatPoints(4.5, "de"), "4,5");
  assert.equal(formatScore(null, 75), "— / 75");
  assert.equal(formatScore(52, 75), "52 / 75");
  assert.equal(formatScore(0, 75), "0 / 75"); // a real 0 stays a 0
  assert.equal(formatPercent(null), "—");
  assert.equal(formatPercent(80), "80 %");
  assert.equal(formatPercent(61.7, "de"), "61,7 %");
});

test("every status has a tone and the profile link keeps the exam type", () => {
  assert.deepEqual(Object.keys(STATUS_TONE).sort(), ["AWAITING_EVALUATION", "EVALUATED", "IN_PROGRESS", "NOT_STARTED", "SUBMITTED"]);
  assert.equal(STATUS_TONE.AWAITING_EVALUATION, "warning");
  assert.equal(STATUS_TONE.EVALUATED, "success");
  assert.equal(attemptHref("a-1", "level:x y"), "/teacher/pruefungen/a-1?exam=level%3Ax%20y");
});

test("a result level is shown in words; nothing yet is not shown as a result", () => {
  const t = (key) => `<${key}>`;
  assert.equal(resultLabel(t, "MULTILEVEL", "B2"), "B2");
  assert.equal(resultLabel(t, "MULTILEVEL", "NICHT_BESTANDEN"), "<multilevelExam.levelNICHT_BESTANDEN>");
  assert.equal(resultLabel(t, "MULTILEVEL", "UNGEKLAERT"), "<multilevelExam.levelUNGEKLAERT>");
  assert.equal(resultLabel(t, "GOETHE_A1", "GUT"), "<goetheA1.gradeGUT>");
  assert.equal(resultLabel(t, "VIZU_LEVEL_CHECK", "A2"), "A2");
  for (const kind of ["MULTILEVEL", "GOETHE_A1", "VIZU_LEVEL_CHECK"]) {
    assert.equal(resultLabel(t, kind, "PENDING"), null); // the internal "still waiting" marker
    assert.equal(resultLabel(t, kind, null), null);
    assert.equal(resultLabel(t, kind, undefined), null);
  }
});

// ---- translations: every key the pages use exists in German and Uzbek with the same {placeholders}

const placeholders = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

function sources(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? sources(path) : /\.(ts|tsx)$/.test(name) ? [path] : [];
  });
}

test("every Prüfungen text exists in de and uz with the same placeholders", () => {
  for (const [key, value] of Object.entries(teacherExamTranslations)) {
    assert.ok(value.de.trim() && value.uz.trim(), `${key} empty`);
    assert.equal(placeholders(value.de), placeholders(value.uz), `${key} placeholders differ`);
  }
});

test("every texam key used in the pages exists (static keys and the dynamic families)", () => {
  const files = [...sources("src/features/teacher/exams"), "src/app/teacher/pruefungen/page.tsx", "src/app/teacher/pruefungen/[attemptId]/page.tsx"];
  const missing = new Set();
  for (const file of files) {
    for (const m of readFileSync(file, "utf8").matchAll(/["'`]texam\.([A-Za-z0-9_]+)["'`]/g)) {
      if (!(m[1] in teacherExamTranslations)) missing.add(`${file}: texam.${m[1]}`);
    }
  }
  assert.deepEqual([...missing], []);
  const families = {
    status_: ["NOT_STARTED", "IN_PROGRESS", "SUBMITTED", "AWAITING_EVALUATION", "EVALUATED"],
    section_: ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"],
    sectionShort_: ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"],
    kind_: ["MULTILEVEL", "GOETHE_A1", "VIZU_LEVEL_CHECK"],
    source_: ["AUTO", "AI", "MANUAL"],
    by_: ["AI", "AUTO"],
    sort_: ["newest", "oldest", "name", "score"],
    blocked_: ["NOT_CLOSED", "OTHER_EVALUATOR", "GOETHE_A1"],
    err_: ["TEIL_MISSING", "TEIL_UNKNOWN", "TEIL_INVALID", "TEIL_NEGATIVE", "TEIL_ABOVE_MAX", "TEIL_STEP", "EVALUATOR_ROLE_REQUIRED",
      "ALREADY_EVALUATED_BY_OTHER", "SECTION_NOT_CLOSED", "SCHEME_NOT_FOR_GOETHE_A1", "ATTEMPT_NOT_FOUND", "ATTEMPT_CANCELLED", "CONVERSION_MISSING"],
  };
  for (const [prefix, names] of Object.entries(families)) {
    for (const name of names) assert.ok(`${prefix}${name}` in teacherExamTranslations, `texam.${prefix}${name} missing`);
  }
});
