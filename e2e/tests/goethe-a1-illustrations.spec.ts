import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Goethe A1 new illustrations (Modelltest 1, 2026-12-11). Local stack only. The review page needs no exam data; the student-side preview needs the local seed
// D:\vz_tmp\work\ga_e2e_seed.py PLUS Modelltest 1's Hören / Sprechen pictures pointing at the new pages (gi_swap.py swap; set E2E_GOETHE_PILOT=1).
const ADMIN_PAGE = "/admin/mock-exams/goethe-a1/illustrations";
const SHOTS = process.env.E2E_SHOTS_DIR;

async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

async function staffLogin(page: Page) {
  await useLanguage(page, "de");
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

const decide = (token: string, asset: string, status: string) =>
  fetch(`${API_URL}/api/v1/admin/goethe-a1/illustrations/${asset}`, {
    method: "PUT", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify({ status }),
  });

test("the admin reviews the 240 pictures of Modelltests 1-10 (approved by the owner): approve / reject is stored, nothing in the exam changes, students are refused", async ({ page }, info) => {
  const mobile = info.project.name.toLowerCase().includes("pixel") || info.project.name.toLowerCase().includes("mobile");
  const [ok, no] = mobile ? ["mt01-h1-q4-a", "mt01-h1-q4-b"] : ["mt01-h1-q3-a", "mt01-h1-q3-b"]; // the two projects run in parallel: own pictures each
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  await decide(admin, ok, "PENDING");
  await decide(admin, no, "PENDING");

  await staffLogin(page);
  await page.goto("/admin/mock-exams/goethe-a1");
  await page.getByTestId("goethe-illustrations-link").click();
  await expect(page).toHaveURL(new RegExp(`${ADMIN_PAGE}$`));
  await expect(page.getByTestId("goethe-illustrations-admin")).toBeVisible();
  await expect(page.locator('[data-testid^="illustration-image-"]')).toHaveCount(240);
  await expect(page.getByTestId("illustration-live-unchanged")).toContainText("ja");
  await expect(page.getByTestId("illustration-status-mt01-h1-q1-a")).toHaveText("Freigegeben"); // the owner's chat approval of the pilot
  await expect(page.getByTestId("illustration-status-mt10-s3-card6")).toHaveText("Freigegeben");
  await expect(page.getByTestId("illustration-composite")).toHaveCount(20); // the twenty full replacement pages (Hören Teil 1 + Sprechen Teil 3 of Modelltests 1-10)
  for (const img of await page.locator('[data-testid^="illustration-image-"], [data-testid="illustration-composite"]').all()) {
    await expect(img).toBeVisible();
    expect(await img.evaluate((el: HTMLImageElement) => el.complete && el.naturalWidth > 0)).toBe(true); // loaded with the staff token
  }
  await noHorizontalScroll(page);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/admin-review-${mobile ? "mobile" : "desktop"}.png`, fullPage: true });

  await page.getByTestId(`illustration-approve-${ok}`).click();
  await expect(page.getByTestId(`illustration-status-${ok}`)).toHaveText("Freigegeben");
  await page.getByTestId(`illustration-reject-${no}`).click();
  await expect(page.getByTestId(`illustration-status-${no}`)).toHaveText("Abgelehnt");
  await page.reload();
  await expect(page.getByTestId(`illustration-${ok}`)).toHaveAttribute("data-status", "APPROVED");
  await expect(page.getByTestId(`illustration-${no}`)).toHaveAttribute("data-status", "REJECTED");
  await expect(page.getByTestId(`illustration-approve-${ok}`)).toBeDisabled();
  await page.getByTestId(`illustration-reset-${ok}`).click();
  await expect(page.getByTestId(`illustration-${ok}`)).toHaveAttribute("data-status", "PENDING");

  const student = await apiToken(await createStudent(), PASSWORD);
  for (const url of ["/admin/goethe-a1/illustrations", `/admin/goethe-a1/illustrations/${ok}/image`]) {
    expect((await fetch(`${API_URL}/api/v1${url}`, { headers: { Authorization: `Bearer ${student}` } })).status).toBe(403);
  }
  expect((await decide(student, ok, "APPROVED")).status).toBe(403);
  expect((await fetch(`${API_URL}/api/v1/admin/goethe-a1/illustrations`)).status).toBe(401);
  await decide(admin, ok, "APPROVED");
  await decide(admin, no, "APPROVED");
});

test("the student's Hören Teil 1 shows the pilot picture page; audio, questions and options are intact", async ({ page }, info) => {
  test.skip(!process.env.E2E_GOETHE_PILOT, "needs the seed with Modelltest 1's Hören picture set to the pilot composite (E2E_GOETHE_PILOT=1)");
  test.setTimeout(120_000);
  const mobile = info.project.name.toLowerCase().includes("pixel") || info.project.name.toLowerCase().includes("mobile");
  await useLanguage(page, "uz");
  await loginViaForm(page, await createStudent(), PASSWORD);
  await expect(page).toHaveURL(/dashboard/);
  await page.goto("/vorbereitung");
  await page.getByRole("button", { name: /tanlash/i }).first().click();
  await page.getByTestId("provider-GOETHE-A1").click();
  await page.getByTestId("goethe-exam-1").getByTestId("start-exam").click();
  await expect(page.getByTestId("exam-overview")).toBeVisible();
  await page.getByTestId("exam-section-HOEREN").getByRole("button").click();

  const questions = page.getByTestId("exam-question");
  await expect(questions).toHaveCount(12);
  for (const i of [0, 1, 5]) await expect(questions.nth(i).getByTestId("exam-option")).toHaveCount(3);
  const picture = page.getByTestId("teil-image").first();
  await expect(picture).toHaveAttribute("src", /mt01-h1-page/);
  await expect(picture).toBeVisible();
  expect(await picture.evaluate((el: HTMLImageElement) => el.complete && el.naturalWidth > 0)).toBe(true);
  await expect(page.locator('img[src*="ga01-h1.jpg"]')).toHaveCount(0);
  await noHorizontalScroll(page);
  expect(await picture.evaluate((el: HTMLImageElement) => el.getBoundingClientRect().width)).toBeLessThanOrEqual(page.viewportSize()!.width);
  if (SHOTS) {
    await picture.scrollIntoViewIfNeeded();
    await page.screenshot({ path: `${SHOTS}/student-hoeren-${mobile ? "mobile" : "desktop"}.png`, fullPage: false });
    await page.screenshot({ path: `${SHOTS}/student-hoeren-${mobile ? "mobile" : "desktop"}-full.png`, fullPage: true });
  }
});

test("the pages of Modelltests 1-10 are the live pictures of their Hören Teil 1 / Sprechen Teil 3 and are served as PNG", async () => {
  test.skip(!process.env.E2E_GOETHE_PUBLISHED, "needs the local database after the publish step (E2E_GOETHE_PUBLISHED=1)");
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const tests = await (await fetch(`${API_URL}/api/v1/admin/goethe-a1/tests`, { headers: { Authorization: `Bearer ${admin}` } })).json();
  for (const n of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) {
    const row = tests[n - 1];
    const preview = JSON.stringify(await (await fetch(`${API_URL}/api/v1/admin/multilevel-exam/model-tests/${row.model_test_id}/preview`, { headers: { Authorization: `Bearer ${admin}` } })).json());
    for (const page of [`mt${String(n).padStart(2, "0")}-h1-page.png`, `mt${String(n).padStart(2, "0")}-s3-sheet.png`]) {
      expect(preview, page).toContain(page);
      const png = await fetch(`${API_URL}/uploads/images/mock-exams/goethe-a1/${page}`);
      expect([png.status, png.headers.get("content-type")], page).toEqual([200, "image/png"]);
    }
    expect(preview).not.toContain(`ga${String(n).padStart(2, "0")}-h1.jpg`);
    expect(preview).not.toContain(`ga${String(n).padStart(2, "0")}-s3.jpg`);
  }
});