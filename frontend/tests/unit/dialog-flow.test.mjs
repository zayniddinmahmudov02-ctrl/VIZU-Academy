import assert from "node:assert/strict";
import { test } from "node:test";

import { clipsAfterAnswer, isRetry, moods, newRequestId, phaseAfterAnswer, phaseAfterSpeech } from "../../src/features/dialog/lib/flow.ts";
import { VoiceActivity, rmsOf } from "../../src/features/dialog/lib/vad.ts";
import { chunksToWav, concatChunks, encodeWav, resample } from "../../src/features/dialog/lib/wav.ts";

const bot = (n, de) => ({ position: n, speaker: "bot", text_de: de, text_uz: de, audio: `turn-${n}` });
const base = {
  outcome: "ACCEPT",
  accepted: true,
  advance: true,
  input_mode: "voice",
  transcript: "x",
  feedback: { de: null, uz: null, corrected: null, evaluated_by: null, word_accuracy: 100, pronunciation: null, basis: null, phoneme_level: false, words: [], issues: [], pronunciation_scored: true },
  retry: { used: 0, max: 3, remaining: 3 },
  say: ["phrase-good"],
  show: null,
  next: { bot_turns: [bot(5, "Wie heißt du?")], student_turn: null },
  completed: false,
  progress: { student_turns: 9, turns_done: 1, percent: 11, retries: 0, position: 4 },
};

test("accepted answer: praise, then the next bot lines", () => {
  const clips = clipsAfterAnswer(base);
  assert.deepEqual(clips.map((c) => c.key), ["phrase-good", "turn-5"]);
  assert.equal(clips[0].text, "Sehr gut!");
  assert.equal(phaseAfterAnswer(base), "accepted");
});

test("retry: says the phrase and the target sentence, never the next bot lines", () => {
  const retry = {
    ...base,
    outcome: "RETRY_PRONUNCIATION",
    accepted: false,
    advance: false,
    say: ["phrase-retry", "target-4"],
    show: { target_de: "Ich heiße Anna.", hint_de: null, hint_uz: null },
  };
  const clips = clipsAfterAnswer(retry);
  assert.deepEqual(clips.map((c) => c.key), ["phrase-retry", "target-4"]);
  assert.equal(clips[0].text, "Bitte wiederhole den Satz.");
  assert.equal(clips[1].text, "Ich heiße Anna.");
  assert.equal(phaseAfterAnswer(retry), "retry");
  assert.ok(isRetry(retry.outcome));
});

test("assisted turn moves on", () => {
  const assisted = { ...base, outcome: "ASSISTED", accepted: false, say: ["target-4", "phrase-no_problem"], show: { target_de: "Ich heiße Anna.", hint_de: null, hint_uz: null } };
  assert.deepEqual(clipsAfterAnswer(assisted).map((c) => c.key), ["target-4", "phrase-no_problem", "turn-5"]);
  assert.equal(phaseAfterAnswer(assisted), "accepted");
  assert.ok(!isRetry("ASSISTED"));
});

test("completion is only shown when the server says so", () => {
  const done = { ...base, completed: true, say_after: ["phrase-done"], next: { bot_turns: [], student_turn: null } };
  assert.equal(phaseAfterAnswer(done), "accepted"); // the scene stays until the closing phrase was spoken; the room then shows the report
  assert.deepEqual(clipsAfterAnswer(done).map((c) => c.key), ["phrase-good", "phrase-done"]);
  assert.equal(phaseAfterAnswer(base), "accepted");
});

test("the microphone starts by itself only with a granted permission", () => {
  const go = (mic, typedMode = false, hasStudentTurn = true) => phaseAfterSpeech({ completed: false, hasStudentTurn, mic, typedMode });
  assert.equal(go("granted"), "listening");
  assert.equal(go("unknown"), "ready");
  assert.equal(go("denied"), "ready");
  assert.equal(go("unsupported"), "ready");
  assert.equal(go("granted", true), "ready");
  assert.equal(go("granted", false, false), "ready");
  assert.equal(phaseAfterSpeech({ completed: true, hasStudentTurn: false, mic: "granted", typedMode: false }), "completed");
});

test("avatar moods follow the phase", () => {
  assert.deepEqual(moods("bot_speaking", null), { bot: "speaking", student: "waiting" });
  assert.equal(moods("listening", null).bot, "listening");
  assert.equal(moods("processing", null).bot, "thinking");
  assert.equal(moods("accepted", "ACCEPT").bot, "correct");
  assert.equal(moods("retry", "RETRY_ANSWER").bot, "incorrect");
  assert.equal(moods("completed", null).bot, "completed");
});

test("request ids are unique and long enough for the API", () => {
  const a = newRequestId();
  const b = newRequestId();
  assert.notEqual(a, b);
  assert.ok(a.length >= 8 && a.length <= 64);
});

test("vad: ends after speech followed by silence", () => {
  const vad = new VoiceActivity({ endSilenceMs: 800, noSpeechMs: 3000 });
  let t = 0;
  let verdict = "wait";
  for (; t < 400; t += 50) verdict = vad.push(0.002, t);
  assert.equal(verdict, "wait");
  for (; t < 1200; t += 50) verdict = vad.push(0.2, t);
  assert.equal(verdict, "speech");
  for (let i = 0; i < 20 && verdict !== "end"; i++, t += 50) verdict = vad.push(0.002, t);
  assert.equal(verdict, "end");
});

test("vad: gives up when nobody speaks and ignores a click", () => {
  const quiet = new VoiceActivity({ noSpeechMs: 2000 });
  let verdict = "wait";
  for (let t = 0; t <= 2100 && verdict === "wait"; t += 50) verdict = quiet.push(0.001, t);
  assert.equal(verdict, "no_speech");
  const click = new VoiceActivity({ noSpeechMs: 2000, minSpeechMs: 250 });
  click.push(0.001, 0);
  click.push(0.3, 50);
  click.push(0.001, 100);
  assert.equal(click.heardSpeech, false);
});

test("vad: a noisy room raises the threshold and the hard limit stops the recording", () => {
  const vad = new VoiceActivity({ maxMs: 1000 });
  for (let t = 0; t < 300; t += 50) vad.push(0.02, t);
  assert.ok(vad.threshold >= 0.06 - 1e-9);
  let verdict = "wait";
  for (let t = 300; t <= 1100 && verdict !== "max"; t += 50) verdict = vad.push(0.02, t);
  assert.equal(verdict, "max");
});

test("rmsOf", () => {
  assert.equal(rmsOf(new Float32Array(0)), 0);
  assert.ok(Math.abs(rmsOf(new Float32Array([0.5, -0.5, 0.5, -0.5])) - 0.5) < 1e-6);
});

test("wav: header, size and 16 kHz mono PCM", () => {
  const samples = new Float32Array(1600).fill(0.5);
  const buf = encodeWav(samples, 16000);
  const view = new DataView(buf);
  const tag = (o) => String.fromCharCode(view.getUint8(o), view.getUint8(o + 1), view.getUint8(o + 2), view.getUint8(o + 3));
  assert.equal(tag(0), "RIFF");
  assert.equal(tag(8), "WAVE");
  assert.equal(view.getUint16(22, true), 1);
  assert.equal(view.getUint32(24, true), 16000);
  assert.equal(view.getUint16(34, true), 16);
  assert.equal(buf.byteLength, 44 + 3200);
  assert.equal(view.getUint32(40, true), 3200);
  assert.ok(Math.abs(view.getInt16(44, true) - 0.5 * 0x7fff) <= 1);
});

test("wav: resampling 48 kHz to 16 kHz and chunk joining", () => {
  const second = new Float32Array(48000).fill(0.1);
  const out = resample(second, 48000, 16000);
  assert.equal(out.length, 16000);
  const { wav, durationMs } = chunksToWav([second.subarray(0, 24000), second.subarray(24000)], 48000);
  assert.equal(durationMs, 1000);
  assert.equal(wav.byteLength, 44 + 32000);
  assert.equal(concatChunks([new Float32Array(2), new Float32Array(3)]).length, 5);
  assert.equal(resample(new Float32Array(0), 48000).length, 0);
});
