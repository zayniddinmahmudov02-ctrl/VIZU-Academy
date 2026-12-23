// node --test tests/unit  (Node >= 22.18 runs the .ts modules directly)
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  HISTORY_TURNS,
  TEACHER_EMOTIONS,
  faceFor,
  formatClock,
  historyPayload,
  languageLabel,
  normalizeEmotion,
  normalizeReplyLang,
  speechTag,
  timeState,
  usedShare,
} from "../../src/features/ai-teacher/lib/voice-chat-model.ts";

test("the clock shows minutes and seconds and never goes negative", () => {
  assert.equal(formatClock(1200), "20:00");
  assert.equal(formatClock(83), "1:23");
  assert.equal(formatClock(5), "0:05");
  assert.equal(formatClock(-4), "0:00");
  assert.equal(formatClock(Number.NaN), "0:00");
  assert.equal(formatClock(59.9), "0:59");
});

test("unknown emotions show the neutral face, known ones pass", () => {
  for (const e of TEACHER_EMOTIONS) assert.equal(normalizeEmotion(e), e);
  assert.equal(normalizeEmotion("angry"), "neutral");
  assert.equal(normalizeEmotion(undefined), "neutral");
  assert.equal(normalizeEmotion(7), "neutral");
});

test("the face follows the phase while listening or thinking, otherwise the answer's emotion", () => {
  assert.equal(faceFor("listening", "happy"), "curious");
  assert.equal(faceFor("thinking", "happy"), "thinking");
  assert.equal(faceFor("speaking", "proud"), "proud");
  assert.equal(faceFor("idle", "concerned"), "concerned");
});

test("the history sent to the server is bounded and has no empty turns", () => {
  const turns = Array.from({ length: 20 }, (_, i) => ({ role: i % 2 ? "assistant" : "user", text: i === 19 ? "   " : `Satz ${i} ${"x".repeat(600)}` }));
  const out = historyPayload(turns);
  assert.ok(out.length <= HISTORY_TURNS);
  assert.ok(out.every((t) => t.text.length <= 400 && t.text.trim().length > 0));
  assert.deepEqual(historyPayload([]), []);
});

test("time state and used share", () => {
  assert.equal(timeState(1200), "ok");
  assert.equal(timeState(120), "low");
  assert.equal(timeState(1), "low");
  assert.equal(timeState(0), "out");
  assert.equal(timeState(-5), "out");
  assert.equal(usedShare(1200, 1200), 0);
  assert.equal(usedShare(1200, 600), 0.5);
  assert.equal(usedShare(1200, -10), 1);
  assert.equal(usedShare(0, 0), 0);
});

test("language label", () => {
  assert.equal(languageLabel("uz"), "uz");
  assert.equal(languageLabel("de"), "de");
  assert.equal(languageLabel("en"), "other");
  assert.equal(languageLabel(null), null);
});

test("the DE / UZ switch: only 'uz' selects Uzbek, anything else (old storage, garbage) is German", () => {
  assert.equal(normalizeReplyLang("uz"), "uz");
  for (const v of ["de", "", null, undefined, "UZ", "tr", 3]) assert.equal(normalizeReplyLang(v), "de");
});

test("the browser voice tag follows the clip language", () => {
  assert.equal(speechTag("uz"), "uz-UZ");
  assert.equal(speechTag("de"), "de-DE");
  assert.equal(speechTag("anything"), "de-DE");
});

test("history keeps the Uzbek explanation when a turn has no German phrase", () => {
  const out = historyPayload([
    { role: "user", text: "Salom" },
    { role: "assistant", text: "", uzbek: "Salom degani Hallo.", replyLang: "uz" },
    { role: "assistant", text: "Hallo!", uzbek: "Salom!" },
    { role: "assistant", text: "  ", uzbek: "" },
  ]);
  assert.deepEqual(out, [
    { role: "user", text: "Salom" },
    { role: "assistant", text: "Salom degani Hallo." },
    { role: "assistant", text: "Hallo!" },
  ]);
});
