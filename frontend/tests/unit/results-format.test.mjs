import assert from "node:assert/strict";
import { test } from "node:test";

import { countUpValue, formatCount, formatUpdated } from "../../src/features/information/lib/results-format.ts";
import { readFileSync } from "node:fs";
import { part2 } from "../../src/lib/i18n/extra/part2.ts";

test("formatCount groups thousands and never shows a negative or broken number", () => {
  assert.equal(formatCount(0), "0");
  assert.equal(formatCount(999), "999");
  assert.equal(formatCount(1000), "1 000");
  assert.equal(formatCount(1234567), "1 234 567");
  assert.equal(formatCount(-5), "0");
  assert.equal(formatCount(Number.NaN), "0");
  assert.equal(formatCount(Number.POSITIVE_INFINITY), "0");
  assert.equal(formatCount(12.6), "13");
});

test("countUpValue starts at 0, ends exactly at the target and never overshoots", () => {
  assert.equal(countUpValue(500, 0), 0);
  assert.equal(countUpValue(500, 1), 500);
  assert.equal(countUpValue(500, 2), 500);
  assert.equal(countUpValue(0, 0.5), 0);
  assert.equal(countUpValue(-10, 1), 0);
  let last = 0;
  for (let step = 0; step <= 20; step += 1) {
    const value = countUpValue(137, step / 20);
    assert.ok(value >= last, "monotonic");
    assert.ok(value <= 137, "never above the target");
    last = value;
  }
});

test("formatUpdated handles real and broken timestamps", () => {
  assert.match(formatUpdated("2026-12-09T10:05:00Z"), /^\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}$/);
  assert.equal(formatUpdated("not a date"), "");
});

test("every results text exists in uz, de, en and ru", () => {
  // translations.ts cannot be imported by node (extensionless imports), so its source text is checked
  const source = readFileSync(new URL("../../src/lib/i18n/translations.ts", import.meta.url), "utf8");
  const keys = [
    "resultsTitle", "resultsSubtitle", "activeStudents", "activeStudentsHint", "certificatesIssued", "certificatesIssuedHint", "videoCompleters",
    "videoCompletersHint", "onlineStudents", "onlineStudentsHint", "moreResults", "totalRegisteredUsers", "totalVideoCourses", "totalOnlineCourses",
    "completedModelTests", "completedLessons", "totalTeachers", "learnedWords", "resultsError", "resultsRetry", "resultsUpdated",
  ];
  for (const key of keys) {
    assert.match(source, new RegExp(`^\\s+${key}: \\{ de: "[^"]+", uz: "[^"]+" \\},`, "m"), `uz/de ${key}`);
    const extra = part2.informationen[key];
    assert.ok(extra?.[0] && extra?.[1], `en/ru ${key}`);
  }
  const uz = {
    resultsTitle: "VIZU Academy natijalari",
    activeStudents: "Faol o'quvchilar",
    certificatesIssued: "Topshirilgan sertifikatlar",
    videoCompleters: "Video kurslarni tugatganlar",
    onlineStudents: "Online kurslarda tahsil olayotganlar",
    moreResults: "Qo'shimcha natijalar",
  };
  for (const [key, text] of Object.entries(uz)) {
    assert.ok(source.includes(`${key}: { de: `) && source.includes(`uz: "${text}" }`), `uz text of ${key}`);
  }
  assert.ok(source.includes(`resultsSubtitle: { de: "Unsere Ergebnisse durch digitale Bildung.", uz: "Raqamli ta'lim orqali erishayotgan natijalarimiz." }`));
});