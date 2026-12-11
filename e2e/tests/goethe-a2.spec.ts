import { expect, test, type Page, type Response } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Goethe A2 Modelltests (2026-12-11). Needs the local stack with the real import: `goethe_a2_import apply` + `goethe_a2_audio apply --publish`
// (10 tests published, the 10 MP3s attached). The AI is off in the test backend: the Super Admin sets the Schreiben / Sprechen points.
type Preview = { sections: { type: string; teile: { questions: { options: { is_correct: boolean }[] }[] }[] }[] };

async function api(path: string, bearer: string, method = "GET", body?: unknown, form?: FormData) {
  return fetch(`${API_URL}/api/v1${path}`, {
    method, headers: { Authorization: `Bearer ${bearer}`, ...(body ? { "Content-Type": "application/json" } : {}) },
    body: form ?? (body ? JSON.stringify(body) : undefined),
  });
}

async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

async function submitSection(page: Page) {
  await page.getByTestId("submit-section").click();
  await page.locator("div.fixed.inset-0").getByRole("button", { name: "Bo'limni topshirish" }).click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
}

/** The model test id of Modelltest `number` and its answer key (admin preview; students never get this). */
async function keyOf(admin: string, number: number) {
  const tests = await (await api("/admin/goethe-a2/tests", admin)).json() as { model_test_id: string; number: number; status: string }[];
  const test = tests.find((t) => t.number === number)!;
  expect(test.status).toBe("PUBLISHED");
  const preview = await (await api(`/admin/multilevel-exam/model-tests/${test.model_test_id}/preview`, admin)).json() as Preview;
  return preview;
}

/** option index per question — right ones, or deliberately wrong ones (a picture letter of a Teil is used only once) */
function picks(preview: Preview, type: string, wrong: boolean): number[] {
  const out: number[] = [];
  for (const teil of preview.sections.find((s) => s.type === type)!.teile) {
    const grid = teil.questions.length > 1 && teil.questions.every((q) => q.options.length === 9);
    const used = new Set<number>();
    for (const q of teil.questions) {
      const right = q.options.findIndex((o) => o.is_correct);
      if (!wrong) { out.push(right); continue; }
      let i = 0;
      while (i === right || (grid && used.has(i))) i++;
      used.add(i);
      out.push(i);
    }
  }
  return out;
}

async function answer(page: Page, chosen: number[]) {
  const questions = page.getByTestId("exam-question");
  await expect(questions).toHaveCount(chosen.length);
  for (const [i, option] of chosen.entries()) {
    const saved = page.waitForResponse((r) => r.url().includes("/answers") && r.request().method() === "PUT");
    await questions.nth(i).getByTestId("exam-option").nth(option).click();
    expect((await saved).status()).toBe(200);
  }
}

/** collects every JSON answer of the API that carries an answer key or a transcript (none may reach the browser during the exam) */
function watchLeaks(page: Page) {
  const leaks: string[] = [];
  const state = { on: true };
  page.on("response", (r: Response) => {
    if (!state.on || !r.url().includes("/api/v1/") || !(r.headers()["content-type"] ?? "").includes("json")) return;
    void r.text().then((body) => { if (/is_correct|transcript|"explanation"|answer_key/.test(body)) leaks.push(r.url()); }).catch(() => undefined);
  });
  return { leaks, stop: () => { state.on = false; } };
}

async function openA2(page: Page) {
  await page.goto("/vorbereitung");
  await page.locator("div.group").filter({ has: page.getByText("A2", { exact: true }) }).getByRole("button", { name: /tanlash/i }).click();
  await page.getByTestId("provider-GOETHE-A2").click();
  await expect(page).toHaveURL(/\/vorbereitung\/goethe-a2$/);
}

async function finishAndGrade(page: Page, admin: string, attemptId: string, raw: number) {
  for (const section of ["SCHREIBEN", "SPRECHEN"]) {
    const graded = await api(`/admin/multilevel-exam/attempts/${attemptId}/sections/${section}/grade`, admin, "PUT", { score: raw, reason: "E2E" });
    expect(graded.status, await graded.clone().text()).toBe(200);
  }
  await page.goto(`/vorbereitung/goethe-a2/ergebnis/${attemptId}`);
}

test("Modelltest 1 is free: all answers right → 100 points; no key or transcript reaches the browser during the exam", async ({ page }) => {
  test.setTimeout(240_000);
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const email = await createStudent();
  const preview = await keyOf(admin, 1);
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);
  const watch = watchLeaks(page);

  await openA2(page);
  await expect(page.locator('[data-testid^="goethe-exam-"]')).toHaveCount(10);
  await expect(page.getByTestId("goethe-exam-1")).toHaveAttribute("data-access", "OPEN");
  await expect(page.getByTestId("goethe-exam-2")).toHaveAttribute("data-access", "LOCKED");
  await expect(page.getByTestId("goethe-a2-disclaimer")).toBeVisible();
  await noHorizontalScroll(page);

  await page.getByTestId("goethe-exam-1").getByTestId("start-exam").click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
  const attemptId = page.url().split("/").pop()!;
  await expect(page.locator('[data-testid^="exam-section-"]').first()).toHaveAttribute("data-testid", "exam-section-LESEN");
  for (const [type, minutes] of [["LESEN", "30"], ["SCHREIBEN", "30"], ["SPRECHEN", "15"]]) {
    await expect(page.getByTestId(`exam-section-${type}`)).toHaveAttribute("data-minutes", minutes);
  }
  await noHorizontalScroll(page);

  // Lesen: 20 tasks, Teil 4 letters a–f or X
  await page.getByTestId("exam-section-LESEN").getByRole("button").click();
  await answer(page, picks(preview, "LESEN", false));
  await noHorizontalScroll(page);
  await submitSection(page);

  // Hören: the shared audio of the test (no controls), pictures visible, 20 tasks
  await page.getByTestId("exam-section-HOEREN").getByRole("button").click();
  const box = page.getByTestId("shared-audio-box");
  await expect(box).toBeVisible();
  await expect(box).toHaveAttribute("data-once", "1");
  await expect(page.getByTestId("shared-audio")).not.toHaveAttribute("controls", /.*/);
  const src = (await page.getByTestId("shared-audio").getAttribute("src"))!;
  expect(src).toContain("/audio-shared/");
  const range = await fetch(src.startsWith("http") ? src : `${API_URL}${src}`, { headers: { Range: "bytes=0-99" } });
  expect(range.status).toBe(206); // phones need byte ranges
  expect(range.headers.get("content-type")).toContain("audio");
  expect(range.headers.get("cache-control")).toContain("no-store");
  const start = page.getByTestId("shared-audio-start");
  if (await start.isVisible()) await start.click();
  await expect.poll(() => page.evaluate(() => (document.querySelector('[data-testid="shared-audio"]') as HTMLAudioElement).currentTime), { timeout: 20_000 }).toBeGreaterThan(0.3);
  // a seek (developer tools) snaps back to the exam clock
  await page.evaluate(() => { (document.querySelector('[data-testid="shared-audio"]') as HTMLAudioElement).currentTime = 600; });
  await expect.poll(() => page.evaluate(() => (document.querySelector('[data-testid="shared-audio"]') as HTMLAudioElement).currentTime), { timeout: 15_000 }).toBeLessThan(120);
  await expect(page.getByTestId("picture-grid")).toBeVisible(); // Teil 2: nine pictures a–i, shown once
  expect(await page.locator('[data-testid="picture-grid"] img').count()).toBe(9);
  expect(await page.locator('[data-testid="exam-option"] img').count()).toBe(15); // Teil 3: pictures a / b / c of five tasks
  // every picture really loads (lazy ones when scrolled to)
  const pictures = page.locator('[data-testid="picture-grid"] img, [data-testid="exam-option"] img');
  for (let i = 0; i < await pictures.count(); i++) {
    await pictures.nth(i).scrollIntoViewIfNeeded();
    await expect.poll(() => pictures.nth(i).evaluate((el) => (el as HTMLImageElement).complete && (el as HTMLImageElement).naturalWidth > 0), { message: `picture ${i}` }).toBe(true);
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await answer(page, picks(preview, "HOEREN", false));
  await noHorizontalScroll(page);
  await submitSection(page);

  // Schreiben: two tasks with a word counter (20–30, 30–40), autosave
  await page.getByTestId("exam-section-SCHREIBEN").getByRole("button").click();
  const boxes = page.getByTestId("writing-answer");
  await expect(boxes).toHaveCount(2);
  for (const [i, range] of ["20–30", "30–40"].entries()) {
    const typed = page.waitForResponse((r) => r.url().includes("/writing/") && r.status() === 200);
    await boxes.nth(i).fill("Hallo! " + "Ich gehe gern in die Schule. ".repeat(7));
    await boxes.nth(i).blur();
    await typed;
    await expect(page.getByTestId("word-count").nth(i)).toContainText(range);
  }
  await noHorizontalScroll(page);
  await submitSection(page);

  // Sprechen: three cards (single practice hint), recorded by the student
  await page.getByTestId("exam-section-SPRECHEN").getByRole("button").click();
  await expect(page.getByTestId("speaking-box")).toHaveCount(3);
  await noHorizontalScroll(page);
  watch.stop(); // the last submit answers with the finished attempt
  await submitSection(page);
  expect(watch.leaks, `answer keys / transcripts reached the browser: ${watch.leaks.join(", ")}`).toEqual([]);

  await finishAndGrade(page, admin, attemptId, 20);
  await expect(page.getByTestId("total-score")).toContainText("100");
  await expect(page.getByTestId("overall-level")).toContainText("sehr gut");
  for (const key of ["total", "written", "speaking"]) await expect(page.getByTestId(`condition-${key}`)).toHaveAttribute("data-ok", "1");
  for (const type of ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"]) await expect(page.getByTestId(`result-${type}`).getByTestId("section-points")).toContainText("25");
  await expect(page.getByTestId("transcripts")).toBeVisible(); // transcripts only now
  await noHorizontalScroll(page);
  // the passed exam has its certificate: number from the server, PDF only for the owner
  await expect(page.getByTestId("goethe-certificate")).toHaveAttribute("data-available", "1");
  await expect(page.getByTestId("goethe-certificate-number")).toContainText("VIZU-GA2-");
  const pdf = page.waitForResponse((r) => r.url().includes("/pdf"));
  await page.getByTestId("goethe-certificate-download").click();
  const pdfResponse = await pdf;
  expect(pdfResponse.status()).toBe(200);
  expect(pdfResponse.headers()["content-type"]).toContain("application/pdf");
  const file = await api(`/my-certificates/ga2:${attemptId}/pdf`, await apiToken(email, PASSWORD));
  expect(file.status).toBe(200);
  expect(Buffer.from(await file.arrayBuffer()).subarray(0, 4).toString()).toBe("%PDF");
  expect((await api(`/my-certificates/ga2:${attemptId}/pdf`, admin)).status, "another user never gets it").toBe(404);
  // control: the same watcher does see keys and transcripts on the result page of a finished attempt (so the empty result above means something)
  const control = watchLeaks(page);
  await page.reload();
  await expect(page.getByTestId("transcripts")).toBeVisible();
  await expect.poll(() => control.leaks.length).toBeGreaterThan(0);

  // the free test is a single attempt: the retake asks for the purchase
  await page.goto("/vorbereitung/goethe-a2");
  await expect(page.getByTestId("goethe-exam-1")).toContainText("100 / 100");
  await expect(page.getByTestId("goethe-exam-1").getByTestId("unlock-exam")).toBeVisible();

  // the certificate list shows it, and the Coin Shop sells the product next to the A1 one (server price, not owned yet)
  await page.goto("/certificates");
  await expect(page.getByText("VIZU-Academy Vorbereitung zum Goethe").first()).toBeVisible();
  await expect(page.getByText("100 / 100").first()).toBeVisible();
  await page.goto("/coin-shop");
  const shop = page.locator('[data-testid="catalog-item"][data-key="product:goethe_a2"]');
  await expect(shop).toBeVisible();
  await expect(shop).toHaveAttribute("data-status", "AVAILABLE");
  await expect(shop).toContainText("29");
  await noHorizontalScroll(page);
});

test("a student buys Modelltests 2–10 (29 000 so'm), takes Modelltest 2 with every answer wrong → 0 points, not passed", async ({ page }) => {
  test.setTimeout(240_000);
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const email = await createStudent();
  const student = await apiToken(email, PASSWORD);
  const preview = await keyOf(admin, 2);
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);

  // the purchase list offers the product with the server's price; the dialog shows the same amount, never sends one
  await page.goto("/purchases/mock-tests");
  await expect(page.getByTestId("goethe-a2-price")).toContainText("29");
  await page.getByTestId("goethe-a2-buy").click();
  await expect(page.getByTestId("goethe-modal")).toBeVisible();
  await expect(page.getByTestId("goethe-amount")).toHaveValue(/29/);
  await noHorizontalScroll(page);
  await page.keyboard.press("Escape");

  const form = new FormData();
  form.append("no_receipt", "true");
  form.append("paid_date", "2026-12-10");
  form.append("paid_time", "10:00");
  const order = await api("/vizu-pay/goethe-a2/orders", student, "POST", undefined, form);
  expect(order.status, await order.clone().text()).toBe(200);
  const orderId = (await order.json()).id as string;
  await openA2(page);
  await expect(page.getByTestId("goethe-exam-2")).toHaveAttribute("data-access", "LOCKED"); // pending opens nothing
  const approved = await api(`/admin/vizu-pay/orders/${orderId}/approve`, admin, "POST", {});
  expect(approved.status, await approved.clone().text()).toBe(200);
  await page.reload();
  await expect(page.getByTestId("goethe-exam-2")).toHaveAttribute("data-access", "OPEN");

  await page.getByTestId("goethe-exam-2").getByTestId("start-exam").click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
  const attemptId = page.url().split("/").pop()!;
  await page.getByTestId("exam-section-LESEN").getByRole("button").click();
  await answer(page, picks(preview, "LESEN", true));
  await submitSection(page);
  await page.getByTestId("exam-section-HOEREN").getByRole("button").click();
  await expect(page.getByTestId("shared-audio-box")).toBeVisible();
  await answer(page, picks(preview, "HOEREN", true));
  await submitSection(page);
  for (const type of ["SCHREIBEN", "SPRECHEN"]) {
    await page.getByTestId(`exam-section-${type}`).getByRole("button").click();
    await submitSection(page);
  }

  await finishAndGrade(page, admin, attemptId, 0);
  await expect(page.getByTestId("total-score")).toContainText("0");
  await expect(page.getByTestId("overall-level")).toContainText("o'tmadi");
  for (const key of ["total", "written", "speaking"]) await expect(page.getByTestId(`condition-${key}`)).toHaveAttribute("data-ok", "0");
  await expect(page.getByTestId("result-LESEN").getByTestId("section-points")).toContainText("0");
  await expect(page.getByTestId("result-HOEREN").getByTestId("section-points")).toContainText("0");
  await expect(page.getByTestId("goethe-certificate")).toHaveAttribute("data-available", "0"); // not passed → no certificate, and only the reason is shown
  await expect(page.getByTestId("goethe-certificate-reason")).toBeVisible();
  await expect(page.getByTestId("goethe-certificate-download")).toHaveCount(0);
  expect((await api(`/my-certificates/ga2:${attemptId}/pdf`, student)).status).toBe(404);
  await noHorizontalScroll(page);

  // the Coin Shop now shows the product as owned (approved purchase)
  await page.goto("/coin-shop");
  await expect(page.locator('[data-testid="catalog-item"][data-key="product:goethe_a2"]')).toHaveAttribute("data-status", "OWNED");
});
