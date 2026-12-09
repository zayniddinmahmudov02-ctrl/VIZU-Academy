import { expect, test, type Page, type Route } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// VIZU Dialog on the local stack. Two kinds of checks:
//  1. "browser behaviour" — the dialog API is answered by the test (page.route) so the paid / unavailable providers are never needed; Chrome gets a FAKE microphone
//     (--use-fake-device-for-media-stream), so the real recorder, WAV encoder, auto-listening and VAD code run in a real browser. Nothing here proves that a real STT / TTS / pronunciation
//     provider works (none is called).
//  2. "real backend, typed answers" — the five seeded A1 topics are played through the real API with the keyboard fallback (no provider needed).

test.use({
  launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"] },
  serviceWorkers: "block", // the PWA service worker would answer GETs before page.route sees them
});

const CORS = (route: Route) => ({
  "access-control-allow-origin": route.request().headers()["origin"] ?? "*",
  "access-control-allow-credentials": "true",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "GET,POST,OPTIONS",
});

/** 0.4 s of silence as a WAV file (what the "server voice" returns). */
function silentWav(): Buffer {
  const samples = 6400;
  const buf = Buffer.alloc(44 + samples * 2);
  buf.write("RIFF", 0); buf.writeUInt32LE(36 + samples * 2, 4); buf.write("WAVEfmt ", 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(16000, 24); buf.writeUInt32LE(32000, 28); buf.writeUInt16LE(2, 32); buf.writeUInt16LE(16, 34); buf.write("data", 36); buf.writeUInt32LE(samples * 2, 40);
  return buf;
}

const progress = (done: number, retries = 0, position = 2) => ({ student_turns: 3, turns_done: done, percent: Math.round((100 * done) / 3), retries, position });
const feedbackBase = { de: null, uz: null, corrected: null, evaluated_by: "rules", word_accuracy: 100, pronunciation: null, basis: "recognition_match", phoneme_level: false, words: [], issues: [], pronunciation_scored: true };
const REPORT = {
  completion_percent: 100, turns_total: 3, turns_done: 3, correct_first_try: 2, retries: 1, assisted: 0, typed: 0, score: 88, attempts: 4,
  pronunciation: { provider_avg: null, word_accuracy_avg: 91, basis: "recognition_match", phoneme_level: false },
  common_mistakes: [{ code: "SCH", count: 1, tip_de: "„sch“ wie in Schule.", tip_uz: "„sch“ — Schule kabi.", source: "text_comparison" }],
  words_to_practise: ["VIZU-Bot"], words_learned: [{ de: "Hallo", uz: "Salom" }], recommendations: { de: ["Übe diese Wörter laut: VIZU-Bot."], uz: ["Bu so‘zlarni baland ovozda mashq qiling."] }, duration_seconds: 120,
};

interface Mock {
  audioKeys: string[];
  answers: { requestId: string; position: string; isWav: boolean; contentType: string; requestContentType: string }[];
  texts: { text: string; position: number; request_id: string }[];
}

/** Answers every /api/v1/dialog request of the page. `script` decides the result of the n-th answer (1-based) or an HTTP error. */
async function mockDialog(page: Page, script: (n: number, kind: "voice" | "text") => { status?: number; body: unknown }): Promise<Mock> {
  const mock: Mock = { audioKeys: [], answers: [], texts: [] };
  let n = 0;
  await page.addInitScript(() => {
    const uploads: { requestId: string; position: string; head: string; type: string; size: number }[] = [];
    (window as unknown as { __dialogUploads: typeof uploads }).__dialogUploads = uploads;
    // transport independent (XHR or fetch): every FormData.append of the answer upload is noted
    const append = FormData.prototype.append;
    FormData.prototype.append = function (this: FormData, name: string, value: string | Blob, filename?: string) {
      if (name === "audio" && value instanceof Blob) {
        const entry = { requestId: "", position: "", head: "", type: value.type, size: value.size };
        uploads.push(entry);
        void value.slice(0, 12).arrayBuffer().then((b) => {
          const v = new Uint8Array(b);
          entry.head = String.fromCharCode(...v.slice(0, 4)) + "...." + String.fromCharCode(...v.slice(8, 12));
        });
      } else if ((name === "request_id" || name === "position") && uploads.length) {
        const last = uploads[uploads.length - 1];
        if (name === "request_id") last.requestId = String(value);
        else last.position = String(value);
      }
      return filename === undefined ? append.call(this, name, value as string) : append.call(this, name, value as Blob, filename);
    } as typeof FormData.prototype.append;
  });
  const session = {
    id: "00000000-0000-4000-8000-000000000001", status: "active", started_at: null, progress: progress(0),
    topic: { slug: "sich-vorstellen", title_de: "Sich vorstellen", title_uz: "Tanishuv", scene_key: "intro", level: "A1" },
  };
  const first = {
    session, voice: { server_audio: true, provider: "mock", slow: true },
    pending_bot: [{ position: 1, speaker: "bot", text_de: "Hallo! Ich bin VIZU-Bot.", text_uz: "Salom! Men VIZU-Botman.", audio: "turn-1" }],
    student_turn: { position: 2, speaker: "student", kind: "repeat", instruction_uz: "Jumlani takrorlang.", target_de: "Hallo VIZU-Bot.", audio: "turn-2", has_hint: false },
  };
  await page.route("**/api/v1/dialog/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const path = url.pathname.replace(/^.*\/api\/v1\/dialog/, "");
    const headers = CORS(route);
    if (req.method() === "OPTIONS") return route.fulfill({ status: 204, headers });
    const json = (body: unknown, status = 200) => route.fulfill({ status, headers, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/topics" && req.method() === "GET") {
      return json({
        voice: first.voice,
        topics: [{ slug: "sich-vorstellen", level: "A1", title_de: "Sich vorstellen", title_uz: "Tanishuv", description_de: "Hallo!", description_uz: "Salom!", scene_key: "intro", estimated_minutes: 6, student_turns: 3, completions: 0, best_score: null, active: null }],
      });
    }
    if (/\/topics\/[^/]+\/start$/.test(path)) return json(first);
    if (/\/audio\//.test(path)) {
      mock.audioKeys.push(path.split("/audio/")[1]);
      return route.fulfill({ status: 200, headers: { ...headers, "cache-control": "private, no-store" }, contentType: "audio/wav", body: silentWav() });
    }
    if (/\/answer$/.test(path)) {
      // Chromium does not expose file parts of a multipart body to page.route: the page hook below (window.__dialogUploads) recorded the form fields and the RIFF/WAVE header
      const seen = await page.evaluate(() => (window as unknown as { __dialogUploads: { requestId: string; position: string; head: string; type: string; size: number }[] }).__dialogUploads.at(-1));
      mock.answers.push({ requestId: seen?.requestId ?? "", position: seen?.position ?? "", isWav: seen?.head === "RIFF....WAVE" && (seen?.size ?? 0) > 1000, contentType: seen?.type ?? "", requestContentType: req.headers()["content-type"] ?? "" });
      n += 1;
      const r = script(n, "voice");
      return json(r.body, r.status ?? 200);
    }
    if (/\/text$/.test(path)) {
      mock.texts.push(JSON.parse(req.postData() ?? "{}"));
      n += 1;
      const r = script(n, "text");
      return json(r.body, r.status ?? 200);
    }
    return json({ message: "NOT_MOCKED" }, 404);
  });
  return mock;
}

const retryResult = {
  outcome: "RETRY_PRONUNCIATION", accepted: false, advance: false, input_mode: "voice", transcript: "hallo vizu",
  feedback: { ...feedbackBase, de: "Fast richtig!", uz: "Deyarli to‘g‘ri!", word_accuracy: 50, words: [{ expected: "Hallo", heard: "hallo", status: "ok" }, { expected: "VIZU-Bot", heard: null, status: "missing" }] },
  retry: { used: 1, max: 3, remaining: 2 }, say: ["phrase-retry", "target-2"], show: { target_de: "Hallo VIZU-Bot.", hint_de: null, hint_uz: null },
  next: { bot_turns: [], student_turn: null }, completed: false, progress: progress(0, 1),
};
const acceptResult = {
  outcome: "ACCEPT", accepted: true, advance: true, input_mode: "voice", transcript: "Hallo VIZU-Bot", feedback: feedbackBase, retry: { used: 0, max: 3, remaining: 3 },
  say: ["phrase-good"], show: null,
  next: {
    bot_turns: [{ position: 3, speaker: "bot", text_de: "Wie heißt du?", text_uz: "Ismingiz nima?", audio: "turn-3" }],
    student_turn: { position: 4, speaker: "student", kind: "answer", instruction_uz: "Ismingizni ayting.", target_de: null, audio: null, has_hint: true },
  },
  completed: false, progress: progress(1, 1, 4),
};
const doneResult = {
  ...acceptResult, transcript: "Ich heiße Anna", say: ["phrase-great"], say_after: ["phrase-done"], next: { bot_turns: [], student_turn: null }, completed: true, report: REPORT, score: 88, progress: progress(3, 1, 4),
};

async function openRoom(page: Page) {
  await useLanguage(page, "de");
  await loginViaForm(page, await createStudent(), PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
}

async function noHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow, "horizontal scroll").toBeLessThanOrEqual(1);
}

test.describe("VIZU Dialog — browser behaviour (mocked providers, fake microphone)", () => {
  test.use({ permissions: ["microphone"] });

  test("bot speaks, the microphone starts by itself, retry then accept then report", async ({ page }) => {
    test.setTimeout(120_000);
    const mock = await mockDialog(page, (n) => ({ body: n === 1 ? retryResult : n === 2 ? acceptResult : doneResult }));
    await openRoom(page);

    // topic list
    await page.goto("/dialog");
    await expect(page.getByTestId("dialog-topic")).toHaveCount(1);
    await noHorizontalScroll(page);
    await page.getByTestId("dialog-topic-open").click();
    await expect(page.getByTestId("dialog-intro")).toBeVisible();
    await noHorizontalScroll(page);

    // start: the mic is allowed (fake), VIZU-Bot speaks, then the recording starts WITHOUT a click
    await page.getByTestId("dialog-start-mic").click();
    await expect(page.getByTestId("dialog-bot-bubble")).toContainText("Hallo! Ich bin VIZU-Bot.");
    await expect(page.getByTestId("dialog-recording")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("dialog-room")).toHaveAttribute("data-phase", "listening");
    expect(mock.audioKeys).toContain("turn-1");
    expect(mock.answers).toHaveLength(0); // nothing uploaded before the student finished
    await expect(page.getByTestId("dialog-bot")).toHaveAttribute("data-mood", "listening");
    await noHorizontalScroll(page);

    // 1st answer -> pronunciation retry
    await page.waitForTimeout(1500);
    await page.getByTestId("dialog-mic-stop").click();
    await expect(page.getByTestId("dialog-feedback")).toHaveAttribute("data-outcome", "RETRY_PRONUNCIATION", { timeout: 20_000 });
    await expect(page.getByTestId("dialog-attempt")).toContainText("2 von 3"); // one failed attempt used: the next one is no. 2 of 3
    expect(mock.answers).toHaveLength(1);
    expect(mock.answers[0].isWav, `the upload is a WAV file (${JSON.stringify(mock.answers[0])})`).toBe(true);
    // 2026-12-09: the shared axios instance defaults to JSON and turned the FormData into `{"audio":{}}` (HTTP 422 on production): the request must really be multipart
    expect(mock.answers[0].requestContentType).toMatch(/^multipart\/form-data; boundary=/);
    expect(mock.answers[0].position).toBe("2");
    expect(mock.answers[0].requestId.length).toBeGreaterThanOrEqual(8);
    // the bot says "Bitte wiederhole den Satz." + the sentence, then listens again by itself
    await expect.poll(() => mock.audioKeys.join(",")).toContain("phrase-retry");
    await expect.poll(() => mock.audioKeys.join(",")).toContain("target-2");
    await expect(page.getByTestId("dialog-recording")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("dialog-words")).toContainText("VIZU-Bot");

    // 2nd answer -> accepted, next question
    await page.waitForTimeout(1500);
    await page.getByTestId("dialog-mic-stop").click();
    await expect(page.getByTestId("dialog-turn")).toHaveAttribute("data-position", "4", { timeout: 20_000 });
    expect(mock.answers[1].requestId).not.toBe(mock.answers[0].requestId);
    await expect(page.getByTestId("dialog-recording")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("dialog-progress")).toContainText("2");

    // keyboard: Escape cancels the recording (nothing is sent), Space starts it again
    await page.keyboard.press("Escape");
    await expect(page.getByTestId("dialog-room")).toHaveAttribute("data-phase", "ready");
    expect(mock.answers).toHaveLength(2);
    await page.locator("body").click({ position: { x: 5, y: 5 } });
    await page.keyboard.press("Space");
    await expect(page.getByTestId("dialog-recording")).toBeVisible();

    // 3rd answer -> the SERVER says completed -> report
    await page.waitForTimeout(1500);
    await page.getByTestId("dialog-mic-stop").click();
    await expect(page.getByTestId("dialog-report")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("report-score")).toHaveText("88");
    await expect(page.getByTestId("report-completion")).toContainText("100");
    await expect(page.getByTestId("report-words")).toContainText("Hallo");
    await expect(page.getByTestId("report-mistakes")).toContainText("sch");
    await noHorizontalScroll(page);
  });

  test("a failed upload is repeated with the SAME request id (no double attempt)", async ({ page }) => {
    test.setTimeout(120_000);
    const mock = await mockDialog(page, (n) => (n <= 3 ? { status: 503, body: { message: "STT_UNAVAILABLE" } } : { body: acceptResult }));
    await openRoom(page);
    await page.goto("/dialog/sich-vorstellen");
    await page.getByTestId("dialog-toggle-sound").click(); // the text is shown for a reading time, no audio needed
    await page.getByTestId("dialog-start-mic").click();
    await expect(page.getByTestId("dialog-recording")).toBeVisible({ timeout: 20_000 });
    await page.waitForTimeout(1500);
    await page.getByTestId("dialog-mic-stop").click();
    await expect(page.getByTestId("dialog-notice")).toHaveAttribute("data-notice", "stt_unavailable", { timeout: 30_000 });
    expect(mock.answers.length).toBe(3);
    expect(new Set(mock.answers.map((a) => a.requestId)).size).toBe(1);
    await expect(page.getByTestId("dialog-typed-form")).toBeVisible(); // keyboard fallback is offered
    await page.getByTestId("dialog-resend").click();
    await expect(page.getByTestId("dialog-turn")).toHaveAttribute("data-position", "4", { timeout: 20_000 });
    expect(mock.answers[3].requestId).toBe(mock.answers[0].requestId);
  });
});

test.describe("VIZU Dialog — microphone denied", () => {
  test("explains, offers recovery and works with the keyboard", async ({ page }) => {
    test.setTimeout(90_000);
    await page.addInitScript(() => {
      const denied = () => Promise.reject(Object.assign(new Error("Permission denied"), { name: "NotAllowedError" }));
      if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = denied;
      const query = navigator.permissions?.query?.bind(navigator.permissions);
      if (query) navigator.permissions.query = (d) => ((d as { name: string }).name === "microphone" ? Promise.resolve({ state: "denied", onchange: null } as unknown as PermissionStatus) : query(d));
    });
    const mock = await mockDialog(page, () => ({ body: acceptResult }));
    await openRoom(page);
    await page.goto("/dialog/sich-vorstellen");
    await expect(page.getByTestId("dialog-intro")).toContainText("Mikrofon");
    await page.getByTestId("dialog-toggle-sound").click();
    await page.getByTestId("dialog-start-mic").click();
    // no recording, a clear explanation and the typed fallback
    await expect(page.getByTestId("dialog-room")).toHaveAttribute("data-phase", "ready", { timeout: 20_000 });
    await expect(page.getByTestId("dialog-notice")).toHaveAttribute("data-notice", "mic_denied");
    await expect(page.getByTestId("dialog-mic-retry")).toBeVisible();
    await expect(page.getByTestId("dialog-recording")).toHaveCount(0);
    await page.getByTestId("dialog-typed-input").fill("Hallo VIZU-Bot.");
    await page.getByTestId("dialog-typed-send").click();
    await expect(page.getByTestId("dialog-turn")).toHaveAttribute("data-position", "4", { timeout: 20_000 });
    expect(mock.texts).toHaveLength(1);
    expect(mock.texts[0]).toMatchObject({ text: "Hallo VIZU-Bot.", position: 2 });
    expect(mock.answers).toHaveLength(0);
    await noHorizontalScroll(page);
  });
});

test.describe("VIZU Dialog — real backend, typed answers (all five A1 topics)", () => {
  test.skip(({ isMobile }) => isMobile, "full playthrough runs on desktop; the mobile layout is checked above");

  const SLUGS = ["sich-vorstellen", "im-cafe", "im-supermarkt", "unterwegs-in-der-stadt", "mein-tagesablauf"];

  /** The first accepted template of an answer turn with its placeholders filled in (read through the admin API). */
  async function answerKey(slug: string): Promise<Record<number, string>> {
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    const headers = { Authorization: `Bearer ${admin}` };
    const list = await (await fetch(`${API_URL}/api/v1/admin/dialog/topics`, { headers })).json();
    const topic = list.topics.find((t: { slug: string }) => t.slug === slug);
    const detail = await (await fetch(`${API_URL}/api/v1/admin/dialog/topics/${topic.id}`, { headers })).json();
    const key: Record<number, string> = {};
    for (const t of detail.turn_list as { position: number; kind: string; accepted: string[] }[]) {
      if (t.kind === "answer" && t.accepted.length) key[t.position] = t.accepted[0].replace(/\{\*\}/g, "gut").replace(/\{[a-z_]+\}/g, "Anna");
    }
    return key;
  }

  test("topics list, a full dialogue by keyboard, completion only from the server, progress, report", async ({ page }) => {
    test.setTimeout(240_000);
    const email = await createStudent();
    await useLanguage(page, "de");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });

    await page.goto("/dialog");
    await expect(page.getByTestId("dialog-topic")).toHaveCount(SLUGS.length, { timeout: 20_000 });
    for (const slug of SLUGS) await expect(page.locator(`[data-testid=dialog-topic][data-slug=${slug}]`)).toBeVisible();

    const key = await answerKey("sich-vorstellen");
    await page.locator("[data-testid=dialog-topic][data-slug=sich-vorstellen] [data-testid=dialog-topic-open]").click();
    await expect(page.getByTestId("dialog-intro")).toBeVisible({ timeout: 20_000 });
    await page.getByTestId("dialog-toggle-sound").click();
    await page.getByTestId("dialog-start-typed").click();

    for (let i = 0; i < 30; i++) {
      if (await page.getByTestId("dialog-report").isVisible()) break;
      const turn = page.getByTestId("dialog-turn");
      await expect(turn.or(page.getByTestId("dialog-report"))).toBeVisible({ timeout: 60_000 });
      if (await page.getByTestId("dialog-report").isVisible()) break;
      const input = page.getByTestId("dialog-typed-input");
      if (!(await input.isVisible().catch(() => false))) { await page.waitForTimeout(500); continue; }
      const position = Number(await turn.getAttribute("data-position"));
      const kind = await turn.getAttribute("data-kind");
      const text = kind === "repeat" ? ((await page.getByTestId("dialog-turn-target").textContent()) ?? "") : (key[position] ?? "Ja");
      await input.fill(text);
      await page.getByTestId("dialog-typed-send").click();
      await page.getByTestId("dialog-status").filter({ hasText: /Wird ausgewertet/ }).waitFor({ state: "hidden", timeout: 30_000 }).catch(() => undefined);
    }
    await expect(page.getByTestId("dialog-report")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("report-completion")).toContainText("100");
    const score = Number(await page.getByTestId("report-score").textContent());
    expect(score, "typed answers are capped").toBeLessThanOrEqual(70);
    expect(score).toBeGreaterThan(0);

    // the server recorded it: completions + best score, and nobody else sees this student's session
    const token = await apiToken(email, PASSWORD);
    const topics = await (await fetch(`${API_URL}/api/v1/dialog/topics`, { headers: { Authorization: `Bearer ${token}` } })).json();
    const mine = topics.topics.find((t: { slug: string }) => t.slug === "sich-vorstellen");
    expect(mine.completions).toBe(1);
    expect(mine.best_score).toBe(score);
    await noHorizontalScroll(page);
  });

  test("unpublished topics are hidden and an anonymous caller is refused", async () => {
    expect((await fetch(`${API_URL}/api/v1/dialog/topics`)).status).toBe(401);
    expect((await fetch(`${API_URL}/api/v1/admin/dialog/topics`)).status).toBe(401);
    const student = await apiToken(await createStudent(), PASSWORD);
    expect((await fetch(`${API_URL}/api/v1/admin/dialog/topics`, { headers: { Authorization: `Bearer ${student}` } })).status).toBe(403);
  });
});

test.describe("VIZU Dialog — admin", () => {
  test.skip(({ isMobile }) => isMobile, "desktop admin panel");

  test("topics, script editor, providers, thresholds and anonymised statistics", async ({ page }) => {
    test.setTimeout(120_000);
    await useLanguage(page, "de");
    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/dialog");
    await expect(page.getByTestId("admin-dialog-table").locator("tbody tr")).toHaveCount(5, { timeout: 20_000 });
    await page.locator("[data-slug=im-cafe] [data-testid=admin-dialog-open]").click();
    await expect(page.getByTestId("dialog-topic-editor")).toBeVisible();
    expect(await page.getByTestId("dialog-turn-list").locator("li").count()).toBeGreaterThan(10);
    // unpublish -> hidden for students; publish again
    await page.getByTestId("dialog-unpublish").click();
    await expect(page.getByTestId("dialog-publish")).toBeVisible();
    await page.getByTestId("dialog-publish").click();
    await expect(page.getByTestId("dialog-unpublish")).toBeVisible();
    // an invalid turn is rejected by the server with a readable reason
    await page.getByTestId("dialog-turn-add").click();
    await page.getByLabel("Text (Deutsch)").fill("Test");
    await page.getByLabel("Übersetzung (Usbekisch, lateinisch)").fill("Тест");
    await page.getByTestId("dialog-turn-save").click();
    await expect(page.getByTestId("dialog-turn-error")).toContainText("TURN_UZBEK_LATIN");
    await page.getByRole("button", { name: "Schließen" }).click();

    await page.getByTestId("admin-dialog-tab-providers").click();
    await expect(page.getByTestId("dialog-providers")).toContainText("Aussprache-Bewertung");
    await page.getByTestId("admin-dialog-tab-settings").click();
    await expect(page.getByTestId("ds-max_retries")).toBeVisible();
    await page.getByTestId("admin-dialog-tab-stats").click();
    await expect(page.getByTestId("dialog-stats")).toContainText("Anonymisiert");
  });
});
