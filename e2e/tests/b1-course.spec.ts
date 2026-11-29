import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, useLanguage } from "./helpers";

// B1 course (2026-11-30), local stack only. The admin builds one Hören task in lesson 1: uploads the audio, enters the questions
// with their keys (incl. Mehrfachauswahl and Satzbildung) and publishes; a student listens, answers and gets the score and progress.
// Needs the B1 structure with lesson 1 published (import_vizu_deutsch_a1 --level B1 … --publish) and FFMPEG_BIN.

const TITLE = "E2E B1 Hören";

async function api(token: string, method: string, url: string, body?: unknown) {
  const res = await fetch(`${API_URL}/api/v1${url}`, {
    method, headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return { status: res.status, json: await res.json().catch(() => null) };
}

async function lessonOne(token: string): Promise<string> {
  const { status, json } = await api(token, "GET", "/lms/levels/B1");
  expect(status).toBe(200);
  const lesson = json.lessons.find((l: { number: number }) => l.number === 1);
  expect(lesson, "B1 lesson 1 must be published in the local database").toBeTruthy();
  return lesson.id as string;
}

async function adminLogin(page: Page) {
  await useLanguage(page, "de");
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

function tone(file: string) {
  execFileSync(process.env.FFMPEG_BIN ?? "ffmpeg", ["-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
    "-metadata", `comment=${Date.now()}`, "-q:a", "5", file]);
}

test.describe.serial("B1 Hören from the admin panel to the student", () => {
  let lessonId = "";
  let taskId = "";

  test.beforeAll(async () => {
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    lessonId = await lessonOne(admin);
    const { json } = await api(admin, "GET", `/admin/lesson-skills/lessons/${lessonId}`);
    for (const old of (json.hoeren ?? []).filter((t: { title: string }) => t.title === TITLE)) await api(admin, "DELETE", `/listenings/${old.id}`);
  });

  test.afterAll(async () => {
    if (!taskId) return;
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    await api(admin, "DELETE", `/listenings/${taskId}`);
  });

  test("admin: task, audio upload, questions with keys and points, publish", async ({ page, isMobile }, info) => {
    test.skip(isMobile, "the admin flow runs on desktop");
    await adminLogin(page);
    await page.goto(`/admin/lessons/${lessonId}?tab=hoeren`);
    await expect(page.getByTestId("admin-hoeren")).toBeVisible();
    await page.getByTestId("hoeren-new").click();
    const dialog = page.getByRole("dialog");
    await dialog.getByRole("textbox").first().fill(TITLE);
    await page.getByTestId("hoeren-save").click();
    const card = page.locator("[data-testid='admin-hoeren'] > *").filter({ hasText: TITLE }).last();
    await expect(card).toBeVisible();

    const file = path.join(info.outputDir, "b1.mp3");
    execFileSync(process.execPath, ["-e", `require('fs').mkdirSync(${JSON.stringify(info.outputDir)},{recursive:true})`]);
    tone(file);
    const chooser = page.waitForEvent("filechooser");
    await card.getByTestId("hoeren-upload").click();
    await (await chooser).setFiles({ name: "B1 1.Unterricht.mp3", mimeType: "audio/mpeg", buffer: readFileSync(file) });
    await expect(card.getByTestId("hoeren-delete-audio")).toBeVisible({ timeout: 30_000 });

    await card.getByTestId("hoeren-questions").click();
    const rows = page.getByTestId("question-row");
    await page.getByTestId("question-add-mc").click();
    await rows.nth(0).getByPlaceholder(/Fragetext/).fill("Wo ist Anna?");
    await rows.nth(0).getByPlaceholder("Option A").fill("zu Hause");
    await rows.nth(0).getByPlaceholder("Option B").fill("im Büro");
    for (const extra of await rows.nth(0).getByPlaceholder(/Option [C-F]/).all()) await extra.fill("im Park");
    await rows.nth(0).getByLabel("Option 2 ist richtig").check();
    await rows.nth(0).getByRole("spinbutton").first().fill("2");

    await page.getByTestId("question-add-mc").click();
    await rows.nth(1).getByLabel("Fragetyp").selectOption("MULTI_SELECT");
    await rows.nth(1).getByPlaceholder(/Fragetext/).fill("Was macht Anna gern?");
    await rows.nth(1).getByLabel("Text Option A").fill("lesen");
    await rows.nth(1).getByLabel("Text Option B").fill("kochen");
    await rows.nth(1).getByLabel("Text Option C").fill("tanzen");
    await rows.nth(1).getByLabel("Option C ist richtig").check();
    await rows.nth(1).getByRole("spinbutton").first().fill("4");

    await page.getByTestId("question-add-mc").click();
    await rows.nth(2).getByLabel("Fragetyp").selectOption("WORD_ORDER");
    await rows.nth(2).getByPlaceholder(/Fragetext/).fill("Bilden Sie den Satz.");
    await rows.nth(2).getByLabel("Richtige Sätze").fill("Anna bleibt heute zu Hause.");
    await rows.nth(2).getByRole("spinbutton").first().fill("4");
    await page.getByTestId("questions-save").click();
    await expect(page.getByTestId("questions-save")).toBeHidden({ timeout: 20_000 });
    await expect(card).toContainText("3 Fragen · 10 Punkte");

    await card.getByTestId("hoeren-toggle-publish").click();
    await expect.poll(async () => {
      const admin = await apiToken(ADMIN.email, ADMIN.password);
      const { json } = await api(admin, "GET", `/admin/lesson-skills/lessons/${lessonId}`);
      const task = json.hoeren.find((t: { title: string }) => t.title === TITLE);
      taskId = task.id;
      return task.is_published;
    }).toBe(true);
  });

  test("student: audio plays, the key stays hidden, the score and progress are counted", async ({ page, isMobile }) => {
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    const found = (await api(admin, "GET", `/admin/lesson-skills/lessons/${lessonId}`)).json.hoeren.find((t: { title: string }) => t.title === TITLE);
    test.skip(!found, "the desktop admin test creates the task");
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    const view = await api(token, "GET", `/lesson-skills/${lessonId}/hoeren`);
    expect(view.status).toBe(200);
    const raw = JSON.stringify(view.json);
    expect(raw).not.toMatch(/is_correct|"correct"|"accepted"|Anna bleibt heute zu Hause/);

    await useLanguage(page, "uz");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
    await page.goto(`/lektion/${lessonId}/hoeren`);
    const task = page.getByTestId("hoeren-task").filter({ hasText: TITLE });
    await expect(task).toBeVisible({ timeout: 20_000 });
    const audio = task.locator("audio").first();
    await expect.poll(() => audio.evaluate((a: HTMLAudioElement) => a.duration), { timeout: 20_000 }).toBeGreaterThan(2);
    await audio.evaluate((a: HTMLAudioElement) => { a.muted = true; return a.play(); });
    await expect.poll(() => audio.evaluate((a: HTMLAudioElement) => a.currentTime), { timeout: 15_000 }).toBeGreaterThan(0.5);

    const questions = task.getByTestId("test-question");
    await expect(questions).toHaveCount(3);
    await questions.nth(0).getByRole("radio", { name: /im Büro/ }).click();
    await questions.nth(1).getByLabel("tanzen").check();
    for (const word of ["Anna", "bleibt", "heute", "zu", "Hause"]) {
      await questions.nth(2).getByTestId("word-order-tile").filter({ hasText: new RegExp(`^${word}$`) }).click();
    }
    await expect(questions.nth(2).getByTestId("word-order-used")).toHaveCount(5);
    // a word can be taken back and added again
    await questions.nth(2).getByTestId("word-order-used").filter({ hasText: /^Hause$/ }).click();
    await questions.nth(2).getByTestId("word-order-tile").filter({ hasText: /^Hause$/ }).click();
    if (!isMobile) {
      const fits = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(fits).toBeLessThanOrEqual(1);
    }
    await task.getByTestId("test-check").click();
    await expect(task.getByTestId("test-result")).toBeVisible({ timeout: 20_000 });
    await expect(task.getByTestId("test-result")).toContainText("100");
    for (const i of [0, 1, 2]) await expect(questions.nth(i)).toHaveAttribute("data-result", "correct");
    await page.screenshot({ path: "test-results/b1-hoeren-result.png", fullPage: true });

    const lesson = await api(token, "GET", `/lms/lessons/${lessonId}`);
    expect(lesson.status).toBe(200);
    const hoeren = lesson.json.competencies.find((c: { kind: string }) => c.kind === "HOEREN");
    expect(["in_progress", "completed"]).toContain(hoeren.progress_status);
    // the admin sees the student's result
    const results = await api(admin, "GET", `/admin/lesson-skills/lessons/${lessonId}/results`);
    expect(JSON.stringify(results.json)).toContain(email);
  });
});
