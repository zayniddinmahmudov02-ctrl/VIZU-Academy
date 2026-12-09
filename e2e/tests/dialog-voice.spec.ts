import fs from "node:fs";

import { expect, test, type Page } from "@playwright/test";

import { API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// VIZU Dialog - the RECORDED answer end to end against the REAL backend (2026-12-09, after the production bug "HTTP 422 on /answer").
// What is real: Chrome's recorder (fake device = real audio frames, a beep), the WAV encoder, axios + FormData, nginx-less FastAPI multipart parsing, audio validation, auth,
// the dialog engine and the database. What is faked: ONLY the speech-to-text provider (and server TTS is off) by `e2e/support/dialog_fake_stt_backend.py`, driven through the
// control file named in DIALOG_STT_CONTROL. So this proves the transport, validation, retry and idempotency behaviour - NOT that a real STT recognises speech.

const CONTROL = process.env.DIALOG_STT_CONTROL ?? "";
test.skip(!CONTROL, "needs the fake-STT backend: e2e/support/dialog_fake_stt_backend.py with DIALOG_STT_CONTROL set");

test.use({
  launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"] },
  serviceWorkers: "block",
  permissions: ["microphone"],
});

const setStt = (cfg: { text?: string; error?: boolean; confidence?: number }) => fs.writeFileSync(CONTROL, JSON.stringify(cfg));
const sttLog = (): { bytes: number; mime: string; head: string; peak: number; error: boolean }[] =>
  fs.existsSync(CONTROL + ".log") ? fs.readFileSync(CONTROL + ".log", "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];

test.beforeEach(() => {
  fs.rmSync(CONTROL + ".log", { force: true });
  setStt({ text: "Hallo" });
});

interface Seen { status: number; contentType: string; requestIds: string[] }

/** Notes every answer upload of the page: the response status, the request Content-Type and the request ids (FormData.append hook: Chromium hides multipart parts). */
async function track(page: Page) {
  const seen: Seen[] = [];
  await page.addInitScript(() => {
    const ids: string[] = [];
    (window as unknown as { __rids: string[] }).__rids = ids;
    const append = FormData.prototype.append;
    FormData.prototype.append = function (this: FormData, name: string, value: string | Blob, filename?: string) {
      if (name === "request_id") ids.push(String(value));
      return filename === undefined ? append.call(this, name, value as string) : append.call(this, name, value as Blob, filename);
    } as typeof FormData.prototype.append;
  });
  page.on("response", (res) => {
    if (res.url().includes("/dialog/sessions/") && res.url().endsWith("/answer")) seen.push({ status: res.status(), contentType: res.request().headers()["content-type"] ?? "", requestIds: [] });
  });
  return { seen, ids: () => page.evaluate(() => (window as unknown as { __rids: string[] }).__rids) };
}

async function openRoom(page: Page) {
  await useLanguage(page, "de");
  await loginViaForm(page, await createStudent(), PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
  await page.goto("/dialog/sich-vorstellen");
  await page.getByTestId("dialog-toggle-sound").click(); // the bot's lines are shown as text for a reading time; the recording starts after them
  await page.getByTestId("dialog-start-mic").click();
  await expect(page.getByTestId("dialog-recording")).toBeVisible({ timeout: 30_000 });
}

/** Records ~1.5 s of the fake microphone and stops by hand. */
async function speak(page: Page) {
  await page.waitForTimeout(1500);
  await page.getByTestId("dialog-mic-stop").click();
}

const target = async (page: Page) => ((await page.getByTestId("dialog-turn-target").textContent()) ?? "").trim();

test.describe("VIZU Dialog - recorded answer, real backend (STT faked)", () => {
  test("the recording is uploaded as multipart, validated by the backend and ACCEPTED (no HTTP 422)", async ({ page }) => {
    test.setTimeout(120_000);
    const t = await track(page);
    await openRoom(page);
    const first = await page.getByTestId("dialog-turn").getAttribute("data-position");
    setStt({ text: await target(page) });
    await speak(page);
    await expect(page.getByTestId("dialog-turn")).not.toHaveAttribute("data-position", first ?? "", { timeout: 30_000 }); // the SERVER accepted and moved on
    expect(t.seen).toHaveLength(1);
    expect(t.seen[0].status).toBe(200);
    expect(t.seen[0].contentType, "real multipart, not JSON").toMatch(/^multipart\/form-data; boundary=/);
    // what the backend really received: one WAV with actual sound in it (the fake microphone's beep), nothing silent, nothing empty
    const log = sttLog();
    expect(log).toHaveLength(1);
    expect(log[0].head).toBe("RIFF");
    expect(log[0].mime).toBe("audio/wav");
    expect(log[0].bytes).toBeGreaterThan(20_000);
    expect(log[0].peak, "the recording is not silence").toBeGreaterThan(500);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  });

  test("a wrong answer is a RETRY decided by the backend, the next recording has a NEW request id and is accepted", async ({ page }) => {
    test.setTimeout(150_000);
    const t = await track(page);
    await openRoom(page);
    const first = await page.getByTestId("dialog-turn").getAttribute("data-position");
    const sentence = await target(page);
    setStt({ text: "Guten Morgen zusammen" });
    await speak(page);
    await expect(page.getByTestId("dialog-feedback")).toHaveAttribute("data-outcome", /^RETRY/, { timeout: 30_000 });
    await expect(page.getByTestId("dialog-turn")).toHaveAttribute("data-position", first ?? "");
    setStt({ text: sentence });
    await expect(page.getByTestId("dialog-recording")).toBeVisible({ timeout: 40_000 }); // after the retry sentence the microphone opens again by itself
    await speak(page);
    await expect(page.getByTestId("dialog-turn")).not.toHaveAttribute("data-position", first ?? "", { timeout: 30_000 });
    expect(t.seen.map((s) => s.status)).toEqual([200, 200]);
    const ids = await t.ids();
    expect(ids).toHaveLength(2);
    expect(new Set(ids).size, "a genuinely new recording gets a new request id").toBe(2);
    expect(sttLog()).toHaveLength(2);
  });

  test("provider error: a clear message, nothing evaluated, the SAME request id is resent once the provider is back", async ({ page }) => {
    test.setTimeout(150_000);
    const t = await track(page);
    await openRoom(page);
    const first = await page.getByTestId("dialog-turn").getAttribute("data-position");
    setStt({ error: true });
    await speak(page);
    await expect(page.getByTestId("dialog-notice")).toHaveAttribute("data-notice", "stt_unavailable", { timeout: 40_000 });
    await expect(page.getByTestId("dialog-feedback")).toHaveCount(0); // no pretend evaluation
    expect(t.seen.map((s) => s.status)).toEqual([503, 503, 503]); // transient: repeated 3x, then given up
    const ids = await t.ids();
    expect(new Set(ids).size, "the repeats of one recording keep one request id").toBe(1);
    expect(sttLog().every((l) => l.error)).toBe(true);
    await expect(page.getByTestId("dialog-typed-form")).toBeVisible(); // keyboard fallback is offered
    setStt({ text: await target(page) });
    await page.getByTestId("dialog-resend").click();
    await expect(page.getByTestId("dialog-turn")).not.toHaveAttribute("data-position", first ?? "", { timeout: 30_000 });
    expect(t.seen.at(-1)?.status).toBe(200);
    expect(new Set(await t.ids()).size).toBe(1);
  });

  test("an expired access token is refreshed and the same recording is sent again (401 once, then 200)", async ({ page }) => {
    test.setTimeout(120_000);
    const t = await track(page);
    let answered = 0;
    await page.route("**/api/v1/dialog/sessions/*/answer", async (route) => {
      answered += 1;
      if (answered === 1) return route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ message: "TOKEN_EXPIRED" }), headers: { "access-control-allow-origin": route.request().headers()["origin"] ?? "*", "access-control-allow-credentials": "true" } });
      return route.continue();
    });
    await openRoom(page);
    const first = await page.getByTestId("dialog-turn").getAttribute("data-position");
    setStt({ text: await target(page) });
    await speak(page);
    await expect(page.getByTestId("dialog-turn")).not.toHaveAttribute("data-position", first ?? "", { timeout: 40_000 });
    expect(answered).toBe(2);
    expect(t.seen.map((s) => s.status)).toEqual([401, 200]);
    expect(sttLog()).toHaveLength(1); // the first (401) call never reached the engine
    await expect(page).toHaveURL(/\/dialog\/sich-vorstellen/); // not thrown out to the login page
  });

  test("a validation error (HTTP 422) is not repeated and not offered for resending: the student records again", async ({ page }) => {
    test.setTimeout(120_000);
    let calls = 0;
    await page.route("**/api/v1/dialog/sessions/*/answer", async (route) => {
      calls += 1;
      return route.fulfill({ status: 422, contentType: "application/json", body: JSON.stringify({ detail: [{ loc: ["body", "audio"], msg: "Field required", type: "missing" }] }),
        headers: { "access-control-allow-origin": route.request().headers()["origin"] ?? "*", "access-control-allow-credentials": "true" } });
    });
    await openRoom(page);
    await speak(page);
    await expect(page.getByTestId("dialog-notice")).toHaveAttribute("data-notice", "rejected", { timeout: 30_000 });
    expect(calls, "a permanent error is sent once, never looped").toBe(1);
    await expect(page.getByTestId("dialog-resend")).toHaveCount(0);
    await expect(page.getByTestId("dialog-mic-start")).toBeVisible(); // a new recording can be started
  });
});

/** 1.2 s, 16 kHz, mono, 440 Hz tone as a WAV file. */
function toneWav(): Buffer {
  const samples = 19200;
  const buf = Buffer.alloc(44 + samples * 2);
  buf.write("RIFF", 0); buf.writeUInt32LE(36 + samples * 2, 4); buf.write("WAVEfmt ", 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(16000, 24); buf.writeUInt32LE(32000, 28); buf.writeUInt16LE(2, 32); buf.writeUInt16LE(16, 34); buf.write("data", 36); buf.writeUInt32LE(samples * 2, 40);
  for (let i = 0; i < samples; i++) buf.writeInt16LE(Math.round(8000 * Math.sin((2 * Math.PI * 440 * i) / 16000)), 44 + i * 2);
  return buf;
}

test.describe("VIZU Dialog - answer API contract (real backend, STT faked)", () => {
  test.skip(({ isMobile }) => isMobile, "API contract, no browser: runs once");

  const form = (position: number, requestId: string, wav: Buffer | null = toneWav()) => {
    const f = new FormData();
    if (wav) f.append("audio", new Blob([new Uint8Array(wav)], { type: "audio/wav" }), "answer.wav");
    f.append("position", String(position));
    f.append("request_id", requestId);
    f.append("duration_ms", "1200");
    return f;
  };
  const answerUrl = (sid: string) => `${API_URL}/api/v1/dialog/sessions/${sid}/answer`;

  test("422 for a JSON body or a missing file, 401 without a login, 404 for someone else's session, replay of a request id", async () => {
    const student = await apiToken(await createStudent(), PASSWORD);
    const auth = { Authorization: `Bearer ${student}` };
    const start = await (await fetch(`${API_URL}/api/v1/dialog/topics/sich-vorstellen/start`, { method: "POST", headers: { ...auth, "Content-Type": "application/json" }, body: "{}" })).json();
    const sid = start.session.id as string;
    const pos = start.student_turn.position as number;
    setStt({ text: start.student_turn.target_de as string });

    // the exact body the broken web client sent: the FormData serialised as JSON -> the file is missing
    const asJson = await fetch(answerUrl(sid), { method: "POST", headers: { ...auth, "Content-Type": "application/json" }, body: JSON.stringify({ audio: {}, position: String(pos), request_id: "e2e-json-body-1" }) });
    expect(asJson.status).toBe(422);
    expect((await fetch(answerUrl(sid), { method: "POST", headers: auth, body: form(pos, "e2e-no-file-0001", null) })).status).toBe(422);
    expect((await fetch(answerUrl(sid), { method: "POST", headers: auth, body: form(pos, "x") })).status, "request_id too short").toBe(422);
    expect(sttLog(), "validation errors never reach the speech-to-text provider").toHaveLength(0);

    expect((await fetch(answerUrl(sid), { method: "POST", body: form(pos, "e2e-anonymous-01") })).status).toBe(401);
    expect((await fetch(answerUrl(sid), { method: "POST", headers: { Authorization: "Bearer not-a-token" }, body: form(pos, "e2e-bad-token-01") })).status).toBe(401);
    const stranger = await apiToken(await createStudent(), PASSWORD);
    expect((await fetch(answerUrl(sid), { method: "POST", headers: { Authorization: `Bearer ${stranger}` }, body: form(pos, "e2e-stranger-001") })).status, "session ownership").toBe(404);
    expect(sttLog()).toHaveLength(0);

    const ok = await fetch(answerUrl(sid), { method: "POST", headers: auth, body: form(pos, "e2e-valid-req-001") });
    expect(ok.status).toBe(200);
    const first = await ok.json();
    expect(first.outcome).toBe("ACCEPT");
    expect(sttLog()).toHaveLength(1);
    const again = await fetch(answerUrl(sid), { method: "POST", headers: auth, body: form(pos, "e2e-valid-req-001") });
    expect(again.status).toBe(200);
    const replay = await again.json();
    expect(replay.replayed).toBe(true);
    expect(replay.outcome).toBe(first.outcome);
    expect(sttLog(), "no second speech-to-text call, no second attempt").toHaveLength(1);
    const wrongPosition = await fetch(answerUrl(sid), { method: "POST", headers: auth, body: form(pos + 2, "e2e-valid-req-001") });
    expect(wrongPosition.status, "a request id cannot be reused for another turn").toBe(409);
  });
});
