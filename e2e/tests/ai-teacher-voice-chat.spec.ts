import { expect, test, type Page } from "@playwright/test";

import { createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// AI Teacher: two panels (text chat / voice chat) and the VIZU-Teacher voice stage: 16:9 on computers, 9:16 on phones, blue stage, laptop with the robot head and
// the name "VIZU-Teacher", emotions, 20-minute counter and the lock. The voice-chat API is stubbed (no AI provider on the local stack); the microphone is
// Chrome's fake device. Local stack only.

test.use({ serviceWorkers: "block", launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"] } });

const SHOTS = process.env.VT_SHOTS ?? "";

function silentWav(seconds = 0.4, rate = 16000): string {
  const n = Math.floor(seconds * rate);
  const buf = Buffer.alloc(44 + n * 2);
  buf.write("RIFF", 0); buf.writeUInt32LE(36 + n * 2, 4); buf.write("WAVEfmt ", 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(rate, 24); buf.writeUInt32LE(rate * 2, 28); buf.writeUInt16LE(2, 32); buf.writeUInt16LE(16, 34); buf.write("data", 36); buf.writeUInt32LE(n * 2, 40);
  return buf.toString("base64");
}

const usage = (used: number) => ({ limit_seconds: 1200, used_seconds: used, remaining_seconds: 1200 - used, turns: used ? 1 : 0, day: "2026-12-23", timezone: "Asia/Tashkent" });
const status = (used = 0, extra: Record<string, unknown> = {}) => ({
  ...usage(used), modes: ["talk", "exam", "coach", "role"], scenarios: ["restaurant", "doctor", "shop", "station", "hotel", "interview", "phone", "neighbour"],
  emotions: ["neutral", "happy", "curious", "thinking", "surprised", "proud", "concerned", "encouraging"], levels: ["A1", "A2", "B1", "B2", "C1"], stt: true, tts: true, tts_uz: true, llm: true, ...extra,
});

async function stubApi(page: Page, opts: { used?: number; status?: Record<string, unknown> } = {}) {
  const calls: { path: string; body: string }[] = [];
  let turn = 0;
  await page.route("**/api/v1/ai-teacher/voice-chat/**", async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname.replace(/^.*voice-chat\//, "");
    const body = route.request().postData() ?? "";
    calls.push({ path, body });
    const uz = /name="reply_lang"\s+uz/.test(body);
    const json = (body: unknown, code = 200) => route.fulfill({ status: code, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "status") return json(status(opts.used ?? 0, opts.status));
    if (path === "start") {
      if (uz) {
        return json({ german: "Hallo, ich heiße Ali.", uzbek: "Salom! Men VIZU-Teacherman. Endi o'zingizni tanishtiring.", correction: null, emotion: "happy", transcript: null, language: null, reply_lang: "uz",
          clips: [{ lang: "uz", text: "Salom! Men VIZU-Teacherman. Endi o'zingizni tanishtiring.", audio: silentWav(), mime: "audio/wav" }, { lang: "de", text: "Hallo, ich heiße Ali.", audio: silentWav(), mime: "audio/wav" }],
          speech_seconds: 0.8, charged_seconds: 1, usage: usage(1) });
      }
      return json({ german: "Hallo! Ich bin VIZU-Teacher. Wie heißt du?", uzbek: "Salom! Men VIZU-Teacherman. Isming nima?", correction: null, emotion: "happy", transcript: null, language: null, reply_lang: "de",
        clips: [{ lang: "de", text: "Hallo! Ich bin VIZU-Teacher. Wie heißt du?", audio: silentWav(), mime: "audio/wav" }], speech_seconds: 0.4, charged_seconds: 1, usage: usage(1) });
    }
    turn += 1;
    return json({ german: turn === 1 ? "Schön, dich kennenzulernen! Woher kommst du?" : "Das ist fast richtig. Sag: Ich komme aus Usbekistan.", uzbek: "Tanishganimdan xursandman! Qayerdansan?",
      correction: turn === 1 ? null : "Ich komme aus Usbekistan (aus + Dativ)", emotion: turn === 1 ? "proud" : "encouraging", transcript: "Ich heiße Ali.", language: "de",
      reply_lang: "de", clips: [{ lang: "de", text: "Schön, dich kennenzulernen!", audio: silentWav(), mime: "audio/wav" }], speech_seconds: 0.4, charged_seconds: 2, usage: usage(1 + turn * 2) });
  });
  return calls;
}

async function login(page: Page) {
  const email = await createStudent();
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
}

async function openVoice(page: Page) {
  await page.goto("/ai-teacher");
  await page.getByTestId("ai-tab-voice").click();
  await expect(page.getByTestId("voice-stage")).toBeVisible({ timeout: 15_000 });
}

test.describe("AI Teacher panels + VIZU-Teacher voice stage", () => {
  test("the switch stays on screen at the end of a long text chat, one tap from the voice chat", async ({ page }) => {
    await login(page);
    await stubApi(page);
    await page.goto("/ai-teacher");
    await expect(page.getByTestId("ai-thread")).toBeVisible();
    await page.getByTestId("ai-thread").evaluate((el) => { (el as HTMLElement).style.minHeight = "3500px"; });
    await page.evaluate(() => { window.scrollTo(0, document.documentElement.scrollHeight); document.querySelector("main")?.scrollTo(0, 99999); });
    await page.waitForTimeout(300);
    const tabs = page.getByTestId("ai-teacher-tabs");
    await expect(tabs).toBeInViewport({ ratio: 1 });
    const top = (await tabs.boundingBox())!.y;
    expect(top).toBeGreaterThan(60);
    expect(top).toBeLessThan(160);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/pinned-switch-${test.info().project.name}.png` });
    await page.getByTestId("ai-tab-voice").click();
    await expect(page.getByTestId("voice-stage")).toBeVisible({ timeout: 15_000 });
  });

  test("two panels with a switch on top; the voice stage has the right shape, the laptop, the robot, the name and the logo", async ({ page, isMobile }) => {
    await login(page);
    await stubApi(page);
    await page.goto("/ai-teacher");
    await expect(page.getByTestId("ai-teacher-tabs")).toBeVisible();
    await expect(page.getByTestId("ai-tab-text")).toHaveAttribute("aria-selected", "true");
    await expect(page.getByText("Matnli chat").first()).toBeVisible();
    await page.getByTestId("ai-tab-voice").click();
    await expect(page.getByTestId("ai-tab-voice")).toHaveAttribute("aria-selected", "true");
    const stage = page.getByTestId("voice-stage");
    await expect(stage).toBeVisible({ timeout: 15_000 });
    const box = (await stage.boundingBox())!;
    const ratio = box.width / box.height;
    if (isMobile) expect(ratio).toBeCloseTo(9 / 16, 1);
    else expect(ratio).toBeCloseTo(16 / 9, 1);
    await expect(page.getByTestId("voice-laptop")).toBeVisible();
    await expect(page.getByTestId("teacher-robot")).toBeVisible();
    await expect(page.getByTestId("teacher-name")).toHaveText("VIZU-Teacher");
    await expect(stage.getByTestId("brand-logo").first()).toBeVisible();
    await expect(page.getByTestId("voice-timer")).toContainText("20:00");
    for (const m of ["talk", "exam", "coach", "role"]) await expect(page.getByTestId(`voice-mode-${m}`)).toBeVisible();
    // blue background, laptop inside the stage, nothing sticks out sideways
    const bg = await stage.evaluate((el) => getComputedStyle(el).backgroundImage);
    expect(bg).toContain("rgb(35, 104, 230)");
    const lap = (await page.getByTestId("voice-laptop").boundingBox())!;
    expect(lap.x).toBeGreaterThanOrEqual(box.x - 1);
    expect(lap.x + lap.width).toBeLessThanOrEqual(box.x + box.width + 1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
    if (SHOTS) await page.getByTestId("voice-stage").screenshot({ path: `${SHOTS}/vt-idle-${isMobile ? "phone" : "desktop"}.png` });
    if (SHOTS && !isMobile) {
      // the eight faces of the robot (design review): the attribute is set by hand, React re-sets it on the next state change
      for (const emotion of ["neutral", "happy", "curious", "thinking", "surprised", "proud", "concerned", "encouraging"]) {
        await page.getByTestId("teacher-robot").evaluate((el, e) => el.setAttribute("data-emotion", e), emotion);
        await page.getByTestId("voice-laptop").screenshot({ path: `${SHOTS}/face-${emotion}.png` });
      }
    }
    // back to the text chat
    await page.getByTestId("ai-tab-text").click();
    await expect(page.getByTestId("voice-stage")).toHaveCount(0);
  });

  test("a conversation: greeting, listening, answer with emotion and correction, the counter goes down, auto microphone", async ({ page, isMobile }) => {
    await login(page);
    const calls = await stubApi(page);
    await openVoice(page);
    await page.getByTestId("voice-mic").click(); // start: permission + greeting
    await expect(page.getByTestId("voice-caption")).toContainText("Hallo! Ich bin VIZU-Teacher", { timeout: 15_000 });
    await expect(page.getByTestId("voice-caption")).toContainText("Salom!");
    await expect(page.getByTestId("teacher-robot")).toHaveAttribute("data-emotion", /happy|curious/);
    await expect(page.getByTestId("voice-timer")).toContainText("19:59");
    // after the greeting the microphone opens by itself
    await expect(page.getByTestId("voice-stage")).toHaveAttribute("data-phase", "listening", { timeout: 15_000 });
    await expect(page.getByTestId("teacher-robot")).toHaveAttribute("data-emotion", "curious");
    if (SHOTS) await page.getByTestId("voice-stage").screenshot({ path: `${SHOTS}/vt-listening-${isMobile ? "phone" : "desktop"}.png` });
    await page.waitForTimeout(900);
    await page.getByTestId("voice-mic").click(); // "send"
    await expect(page.getByTestId("voice-caption")).toContainText("Schön, dich kennenzulernen", { timeout: 15_000 });
    await expect(page.getByTestId("teacher-robot")).toHaveAttribute("data-emotion", "proud");
    await expect(page.getByTestId("voice-timer")).toContainText("19:57");
    if (SHOTS) await page.getByTestId("voice-stage").screenshot({ path: `${SHOTS}/vt-proud-${isMobile ? "phone" : "desktop"}.png` });
    // second turn: a correction and an encouraging face
    await expect(page.getByTestId("voice-stage")).toHaveAttribute("data-phase", "listening", { timeout: 15_000 });
    await page.waitForTimeout(900);
    await page.getByTestId("voice-mic").click();
    await expect(page.getByTestId("voice-correction")).toContainText("Ich komme aus Usbekistan", { timeout: 15_000 });
    await expect(page.getByTestId("teacher-robot")).toHaveAttribute("data-emotion", "encouraging");
    if (SHOTS) await page.getByTestId("voice-stage").screenshot({ path: `${SHOTS}/vt-correction-${isMobile ? "phone" : "desktop"}.png` });
    // the server got mode / level and the history, never an empty answer
    const turnCalls = calls.filter((c) => c.path === "turn");
    expect(turnCalls.length).toBeGreaterThanOrEqual(2);
    expect(turnCalls[1].body).toContain("Hallo! Ich bin VIZU-Teacher");
    // switching the mode ends the session; the transcript lists the conversation
    await page.getByTestId("voice-mode-exam").click();
    await expect(page.getByTestId("voice-mode-exam")).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByTestId("voice-stage")).toHaveAttribute("data-phase", "idle");
    await page.getByTestId("voice-transcript").locator("summary").click();
    await expect(page.getByTestId("voice-transcript")).toContainText("Ich heiße Ali.");
  });

  test("the DE / UZ switch: Uzbek explanation first, then the German phrase to repeat; the choice is remembered", async ({ page }) => {
    await login(page);
    const calls = await stubApi(page);
    await openVoice(page);
    await expect(page.getByTestId("voice-lang-de")).toHaveAttribute("aria-pressed", "true");
    await page.getByTestId("voice-lang-uz").click();
    await expect(page.getByTestId("voice-lang-uz")).toHaveAttribute("aria-pressed", "true");
    await page.getByTestId("voice-mic").click();
    await expect(page.getByTestId("voice-caption-uz")).toContainText("Endi o'zingizni tanishtiring", { timeout: 15_000 });
    await expect(page.getByTestId("voice-phrase")).toContainText("Hallo, ich heiße Ali.");
    if (SHOTS) await page.getByTestId("voice-stage").screenshot({ path: `${SHOTS}/vt-uz-${test.info().project.name}.png` });
    expect(calls.find((c) => c.path === "start")!.body).toMatch(/name="reply_lang"\s+uz/);
    await expect(page.getByTestId("voice-credit")).toContainText("Gapiring");
    // remembered after a reload; back to German on request
    await page.reload();
    await page.getByTestId("ai-tab-voice").click();
    await expect(page.getByTestId("voice-lang-uz")).toHaveAttribute("aria-pressed", "true");
    await page.getByTestId("voice-lang-de").click();
    await expect(page.getByTestId("voice-lang-de")).toHaveAttribute("aria-pressed", "true");
  });

  test("the Uzbek voice is missing: the switch still works and says so", async ({ page }) => {
    await login(page);
    await stubApi(page, { status: { tts_uz: false } });
    await openVoice(page);
    await page.getByTestId("voice-lang-uz").click();
    await expect(page.getByTestId("voice-uz-note")).toBeVisible();
    await expect(page.getByTestId("voice-credit")).toHaveCount(0);
  });

  test("the 20 minutes are used up: the stage is locked and points to the text chat", async ({ page }) => {
    await login(page);
    await stubApi(page, { used: 1200 });
    await openVoice(page);
    await expect(page.getByTestId("voice-limit")).toBeVisible();
    await expect(page.getByTestId("voice-limit")).toContainText("20 daqiqa");
    await expect(page.getByTestId("voice-timer")).toHaveAttribute("data-state", "out");
    await expect(page.getByTestId("voice-mic")).toBeDisabled();
    await page.getByTestId("voice-limit").getByRole("button").click();
    await expect(page.getByTestId("ai-tab-text")).toHaveAttribute("aria-selected", "true");
  });

  test("role-play shows the situation picker and the low-time warning", async ({ page }) => {
    await login(page);
    await stubApi(page, { used: 1100 });
    await openVoice(page);
    await expect(page.getByTestId("voice-timer")).toHaveAttribute("data-state", "low");
    await expect(page.getByTestId("voice-scenario")).toHaveCount(0);
    await page.getByTestId("voice-mode-role").click();
    await expect(page.getByTestId("voice-scenario")).toBeVisible();
    await expect(page.getByTestId("voice-mic")).toBeEnabled();
  });

  test("the voice chat is explained as unavailable when the server cannot do it", async ({ page }) => {
    await login(page);
    await stubApi(page, { status: { llm: false } });
    await page.goto("/ai-teacher");
    await page.getByTestId("ai-tab-voice").click();
    await expect(page.getByTestId("voice-chat-unavailable")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByTestId("voice-stage")).toHaveCount(0);
  });
});
