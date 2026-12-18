import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Goethe A1 Modelltests (2026-11-30). Needs the local seed D:\vz_tmp\work\ga_e2e_seed.py: Modelltest 1 published (Hören keys a / r),
// 2–10 drafts. The AI is off in the test backend: the Super Admin sets the Schreiben points.
async function api(path: string, bearer: string, method = "GET", body?: unknown) {
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method, headers: { Authorization: `Bearer ${bearer}`, ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return res;
}

async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

async function submitSection(page: Page) {
  await page.getByTestId("submit-section").click();
  await page.locator("div.fixed.inset-0").getByRole("button", { name: "Bo'limni topshirish" }).click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
}

test("a student takes Modelltest 1, passes and gets the certificate; the admin sees the attempt", async ({ page, browser }) => {
  test.setTimeout(180_000);
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const email = await createStudent();
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);

  await page.goto("/vorbereitung");
  await page.getByRole("button", { name: /tanlash/i }).first().click(); // A1
  await page.getByTestId("provider-GOETHE-A1").click();
  await expect(page).toHaveURL(/\/vorbereitung\/goethe-a1$/);
  await expect(page.locator('[data-testid^="goethe-exam-"]')).toHaveCount(10);
  await expect(page.getByTestId("goethe-exam-2")).toHaveAttribute("data-access", "PREPARING");
  await expect(page.getByTestId("goethe-disclaimer")).toBeVisible();
  await noHorizontalScroll(page);

  const first = page.getByTestId("goethe-exam-1");
  await expect(first).toHaveAttribute("data-access", "OPEN");
  const testId = (await (await api("/admin/goethe-a1/tests", admin)).json())[0].model_test_id as string;
  const preview = await (await api(`/admin/multilevel-exam/model-tests/${testId}/preview`, admin)).json();
  const correct = (type: string): number[] => preview.sections.find((s: { type: string }) => s.type === type).teile
    .flatMap((t: { questions: { options: { is_correct: boolean }[] }[] }) => t.questions)
    .map((q: { options: { is_correct: boolean }[] }) => q.options.findIndex((o) => o.is_correct));

  await first.getByTestId("start-exam").click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
  const attemptId = page.url().split("/").pop()!;
  const cards = page.locator('[data-testid^="exam-section-"]');
  await expect(cards.first()).toHaveAttribute("data-testid", "exam-section-HOEREN");
  await noHorizontalScroll(page);

  for (const type of ["HOEREN", "LESEN"]) {
    await page.getByTestId(`exam-section-${type}`).getByRole("button").click();
    const questions = page.getByTestId("exam-question");
    await expect(questions).toHaveCount(12);
    if (type === "HOEREN") await expect(page.locator(`img[src*="${process.env.E2E_HOEREN_IMAGE ?? "ga01-h1.jpg"}"]`)).toBeVisible();
    for (const [i, option] of correct(type).entries()) {
      const saved = page.waitForResponse((r) => r.url().includes("/answers") && r.request().method() === "PUT");
      await questions.nth(i).getByTestId("exam-option").nth(option).click();
      expect((await saved).status()).toBe(200);
    }
    await noHorizontalScroll(page);
    await submitSection(page);
  }

  await page.getByTestId("exam-section-SCHREIBEN").getByRole("button").click();
  const typed = page.waitForResponse((r) => r.url().includes("/writing/") && r.status() === 200);
  await page.getByTestId("writing-answer").fill("Hallo! " + "Ich gehe gern in die Schule. ".repeat(6));
  await page.getByTestId("writing-answer").blur();
  await typed;
  await noHorizontalScroll(page);
  await submitSection(page);

  await page.getByTestId("exam-section-SPRECHEN").getByRole("button").click();
  await expect(page.getByTestId("speaking-box")).toHaveCount(3);
  await expect(page.locator(`img[src*="${process.env.E2E_SPRECHEN_IMAGE ?? "ga01-s3.jpg"}"]`)).toBeVisible();
  await noHorizontalScroll(page);
  await submitSection(page);

  await page.getByRole("link").filter({ has: page.getByRole("button") }).last().click();
  await expect(page).toHaveURL(new RegExp(`/goethe-a1/ergebnis/${attemptId}`));
  await expect(page.getByTestId("final-pending")).toBeVisible();
  await expect(page.getByTestId("goethe-certificate")).toHaveAttribute("data-available", "0");

  const graded = await api(`/admin/multilevel-exam/attempts/${attemptId}/sections/SCHREIBEN/grade`, admin, "PUT", { score: 12, reason: "E2E" });
  expect(graded.status, await graded.clone().text()).toBe(200);
  await page.reload();
  // every part counts 25 points: Hören 25 + Lesen 25 + Schreiben 25 + Sprechen 0 (nothing recorded) = 75; three parts passed, Sprechen not → the exam is
  // "nicht bestanden", but the certificate lists the three passed parts
  await expect(page.getByTestId("total-score")).toContainText("75");
  await expect(page.getByTestId("overall-level")).toContainText("o'tmadi");
  await expect(page.getByTestId("result-HOEREN").getByTestId("section-passed")).toHaveAttribute("data-passed", "1");
  await expect(page.getByTestId("result-SPRECHEN").getByTestId("section-passed")).toHaveAttribute("data-passed", "0");
  await expect(page.getByTestId("goethe-certificate")).toHaveAttribute("data-available", "1");
  await expect(page.getByTestId("goethe-certificate-number")).toContainText("VIZU-GA1-");
  await expect(page.getByTestId("result-HOEREN").getByTestId("section-points")).toContainText("25");
  await noHorizontalScroll(page);
  const pdf = page.waitForResponse((r) => r.url().includes("/pdf"));
  await page.getByTestId("goethe-certificate-download").click();
  const response = await pdf;
  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toContain("application/pdf");
  const file = await api(`/my-certificates/ga1:${attemptId}/pdf`, await apiToken(email, PASSWORD));
  expect(file.status).toBe(200);
  expect(Buffer.from(await file.arrayBuffer()).subarray(0, 4).toString()).toBe("%PDF");

  await page.goto("/certificates");
  await expect(page.getByText("VIZU-Academy Vorbereitung zum Goethe").first()).toBeVisible();
  await expect(page.getByText("75 / 100").first()).toBeVisible();

  const context = await browser.newContext();
  const staff = await context.newPage();
  await useLanguage(staff, "de");
  await loginViaForm(staff, ADMIN.email, ADMIN.password);
  await staff.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await staff.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(staff).toHaveURL(/\/admin/);
  await staff.goto("/admin/mock-exams/goethe-a1");
  await expect(staff.locator('[data-testid^="goethe-admin-test-"]')).toHaveCount(10);
  await expect(staff.getByTestId("goethe-admin-test-1")).toHaveAttribute("data-status", "PUBLISHED");
  await expect(staff.getByTestId("goethe-admin-test-2").getByTestId("goethe-admin-publish")).toBeDisabled();
  await expect(staff.getByTestId("keys-card")).toBeVisible();
  await expect(staff.getByTestId("ml-audio-summary")).toContainText("/ 20");
  await staff.getByRole("row").filter({ hasText: "75 / 100" }).first().click();
  await expect(staff.getByTestId("override-score-SPRECHEN")).toHaveAttribute("max", "12");
  await expect(staff.getByTestId("override-raw-SPRECHEN")).toHaveCount(0);
  await context.close();
});
