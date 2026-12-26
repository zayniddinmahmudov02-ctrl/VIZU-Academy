import { expect, test, type Page, type Response } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Goethe B1 Modelltests (2026-12-26). Needs the local stack with the real import: `goethe_b1_import apply` + `goethe_b1_audio apply --publish`
// (10 tests published, the 10 MP3s attached). The AI is off in the test backend: the Super Admin sets the Schreiben / Sprechen points.
test.use({ permissions: ["microphone"], launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] } });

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

async function keyOf(admin: string, number: number) {
  const tests = await (await api("/admin/goethe-b1/tests", admin)).json() as { model_test_id: string; number: number; status: string }[];
  const found = tests.find((t) => t.number === number)!;
  expect(found.status).toBe("PUBLISHED");
  return await (await api(`/admin/multilevel-exam/model-tests/${found.model_test_id}/preview`, admin)).json() as Preview;
}

/** option index per question — the right one, or deliberately a wrong one */
function picks(preview: Preview, type: string, wrong: boolean): number[] {
  return preview.sections.find((s) => s.type === type)!.teile.flatMap((teil) =>
    teil.questions.map((q) => {
      const right = q.options.findIndex((o) => o.is_correct);
      return wrong ? (right === 0 ? 1 : 0) : right;
    }));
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

function watchLeaks(page: Page) {
  const leaks: string[] = [];
  const state = { on: true };
  page.on("response", (r: Response) => {
    if (!state.on || !r.url().includes("/api/v1/") || !(r.headers()["content-type"] ?? "").includes("json")) return;
    void r.text().then((body) => { if (/is_correct|transcript|"explanation"|answer_key/.test(body)) leaks.push(r.url()); }).catch(() => undefined);
  });
  return { leaks, stop: () => { state.on = false; } };
}

async function openB1(page: Page) {
  await page.goto("/vorbereitung");
  await page.locator("div.group").filter({ has: page.getByText("B1", { exact: true }) }).getByRole("button", { name: /tanlash/i }).click();
  await page.getByTestId("provider-GOETHE-B1").click();
  await expect(page).toHaveURL(/\/vorbereitung\/goethe-b1$/);
}

async function grade(admin: string, attemptId: string, points: number) {
  for (const section of ["SCHREIBEN", "SPRECHEN"]) {
    const graded = await api(`/admin/multilevel-exam/attempts/${attemptId}/sections/${section}/grade`, admin, "PUT", { score: points, reason: "E2E" });
    expect(graded.status, await graded.clone().text()).toBe(200);
  }
}

test("Modelltest 1 is free: Lesen / Hören automatic, writing panel, voice recordings; all four modules passed → certificate", async ({ page }) => {
  test.setTimeout(420_000);
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const email = await createStudent();
  const preview = await keyOf(admin, 1);
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);
  const watch = watchLeaks(page);

  await openB1(page);
  await expect(page.locator('[data-testid^="goethe-exam-"]')).toHaveCount(10);
  await expect(page.getByTestId("goethe-exam-1")).toHaveAttribute("data-access", "OPEN");
  await expect(page.getByTestId("goethe-exam-2")).toHaveAttribute("data-access", "LOCKED");
  await expect(page.getByTestId("goethe-b1-footer")).toBeVisible();
  await noHorizontalScroll(page);

  await page.getByTestId("goethe-exam-1").getByTestId("start-exam").click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
  const attemptId = page.url().split("/").pop()!;
  await expect(page.locator('[data-testid^="exam-section-"]').first()).toHaveAttribute("data-testid", "exam-section-LESEN");
  for (const [type, minutes] of [["LESEN", "65"], ["SCHREIBEN", "60"], ["SPRECHEN", "30"]]) {
    await expect(page.getByTestId(`exam-section-${type}`)).toHaveAttribute("data-minutes", minutes);
  }

  // Lesen: 30 tasks in five Teile (Teil 2 = two texts)
  await page.getByTestId("exam-section-LESEN").getByRole("button").click();
  await expect(page.getByTestId("paper-teil")).toHaveCount(6);
  await answer(page, picks(preview, "LESEN", false));
  await noHorizontalScroll(page);
  await submitSection(page);

  // Hören: one audio for the module, played once, no controls; 30 tasks
  await page.getByTestId("exam-section-HOEREN").getByRole("button").click();
  await expect(page.getByTestId("shared-audio-box")).toHaveAttribute("data-once", "1");
  await expect(page.getByTestId("shared-audio")).not.toHaveAttribute("controls", /.*/);
  const src = (await page.getByTestId("shared-audio").getAttribute("src"))!;
  const range = await fetch(src.startsWith("http") ? src : `${API_URL}${src}`, { headers: { Range: "bytes=0-99" } });
  expect(range.status).toBe(206);
  expect(range.headers.get("cache-control")).toContain("no-store");
  const start = page.getByTestId("shared-audio-start");
  if (await start.isVisible()) await start.click();
  await expect.poll(() => page.evaluate(() => (document.querySelector('[data-testid="shared-audio"]') as HTMLAudioElement).currentTime), { timeout: 20_000 }).toBeGreaterThan(0.3);
  await answer(page, picks(preview, "HOEREN", false));
  await noHorizontalScroll(page);
  await submitSection(page);

  // Schreiben: three tasks, each with its writing panel (umlaut keys, word counter, autosave)
  await page.getByTestId("exam-section-SCHREIBEN").getByRole("button").click();
  const boxes = page.getByTestId("writing-answer");
  await expect(boxes).toHaveCount(3);
  for (const [i, target] of ["~80", "~80", "~40"].entries()) {
    const typed = page.waitForResponse((r) => r.url().includes("/writing/") && r.status() === 200);
    await boxes.nth(i).fill("Hallo! " + "Ich gehe gern in die Schule. ".repeat(7));
    await boxes.nth(i).blur();
    await typed;
    await expect(page.getByTestId("word-count").nth(i)).toContainText(target);
  }
  await noHorizontalScroll(page);
  await submitSection(page);

  // Sprechen: three Teile, each recorded with the microphone and sent
  await page.getByTestId("exam-section-SPRECHEN").getByRole("button").click();
  const speaking = page.getByTestId("speaking-box");
  await expect(speaking).toHaveCount(3);
  for (let i = 0; i < 3; i++) {
    const box = speaking.nth(i);
    await box.getByRole("button", { name: /yozishni boshlash|aufnahme starten/i }).click();
    await page.waitForTimeout(1800);
    await box.getByRole("button", { name: /to'xtatish|stopp/i }).click();
    const uploaded = page.waitForResponse((r) => r.url().includes("/speaking/") && r.request().method() === "POST");
    await box.getByTestId("save-recording").click();
    expect((await uploaded).status()).toBe(200);
  }
  await noHorizontalScroll(page);
  watch.stop();
  await submitSection(page);
  expect(watch.leaks, `answer keys / transcripts reached the browser: ${watch.leaks.join(", ")}`).toEqual([]);

  await grade(admin, attemptId, 80);
  await page.goto(`/vorbereitung/goethe-b1/ergebnis/${attemptId}`);
  await expect(page.getByTestId("total-score")).toContainText("90"); // (100 + 100 + 80 + 80) / 4
  await expect(page.getByTestId("overall-level")).toContainText("sehr gut");
  for (const [type, points] of [["LESEN", "100"], ["HOEREN", "100"], ["SCHREIBEN", "80"], ["SPRECHEN", "80"]]) {
    await expect(page.getByTestId(`result-${type}`)).toHaveAttribute("data-passed", "1");
    await expect(page.getByTestId(`result-${type}`).getByTestId("section-points")).toContainText(points);
  }
  await expect(page.getByTestId("transcripts")).toBeVisible();
  await noHorizontalScroll(page);
  await expect(page.getByTestId("goethe-certificate")).toHaveAttribute("data-available", "1");
  await expect(page.getByTestId("goethe-certificate-number")).toContainText("VIZU-GB1-");
  const file = await api(`/my-certificates/gb1:${attemptId}/pdf`, await apiToken(email, PASSWORD));
  expect(file.status).toBe(200);
  expect(Buffer.from(await file.arrayBuffer()).subarray(0, 4).toString()).toBe("%PDF");
  expect((await api(`/my-certificates/gb1:${attemptId}/pdf`, admin)).status, "another user never gets it").toBe(404);

  // the free test is a single attempt; the Coin Shop sells the product (server price)
  await page.goto("/vorbereitung/goethe-b1");
  await expect(page.getByTestId("goethe-exam-1").getByTestId("unlock-exam")).toBeVisible();
  await page.goto("/coin-shop");
  const shop = page.locator('[data-testid="catalog-item"][data-key="product:goethe_b1"]');
  await expect(shop).toHaveAttribute("data-status", "AVAILABLE");
  await expect(shop).toContainText("29");
});

test("a student buys Modelltests 2–10 (29 000 so'm), takes Modelltest 2 with every answer wrong → 0, not passed", async ({ page }) => {
  test.setTimeout(300_000);
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const email = await createStudent();
  const student = await apiToken(email, PASSWORD);
  const preview = await keyOf(admin, 2);
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);

  await page.goto("/purchases/mock-tests");
  await expect(page.getByTestId("goethe-b1-price")).toContainText("29");
  await page.getByTestId("goethe-b1-buy").click();
  await expect(page.getByTestId("goethe-modal")).toBeVisible();
  await expect(page.getByTestId("goethe-amount")).toHaveValue(/29/);
  await noHorizontalScroll(page);
  await page.keyboard.press("Escape");

  const form = new FormData();
  form.append("no_receipt", "true");
  form.append("paid_date", "2026-12-25");
  form.append("paid_time", "10:00");
  const order = await api("/vizu-pay/goethe-b1/orders", student, "POST", undefined, form);
  expect(order.status, await order.clone().text()).toBe(200);
  const orderId = (await order.json()).id as string;
  await openB1(page);
  await expect(page.getByTestId("goethe-exam-2")).toHaveAttribute("data-access", "LOCKED");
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

  await page.goto(`/vorbereitung/goethe-b1/ergebnis/${attemptId}`);
  await expect(page.getByTestId("total-score")).toContainText("0");
  await expect(page.getByTestId("overall-level")).toContainText("o'tmadi");
  for (const type of ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"]) await expect(page.getByTestId(`result-${type}`)).toHaveAttribute("data-passed", "0");
  await expect(page.getByTestId("goethe-certificate")).toHaveAttribute("data-available", "0");
  await expect(page.getByTestId("goethe-certificate-download")).toHaveCount(0);
  expect((await api(`/my-certificates/gb1:${attemptId}/pdf`, student)).status).toBe(404);
  await noHorizontalScroll(page);

  await page.goto("/coin-shop");
  await expect(page.locator('[data-testid="catalog-item"][data-key="product:goethe_b1"]')).toHaveAttribute("data-status", "OWNED");
});
