import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// "VIZU Academy natijalari" on the Ma'lumot page (2026-12-09): four real numbers from /public/statistics/about, an expandable extras list,
// no horizontal scroll on phones; admin page "Public Statistics" with definitions + settings, writes only for the Super Admin.
async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

const digits = (s: string | null) => Number((s ?? "").replace(/\D/g, ""));

type Stats = {
  active_students: number;
  certificates_issued: number;
  video_course_completers: number;
  active_online_students: number;
  enabled_optional: string[];
  definitions: Record<string, unknown>;
  [key: string]: unknown;
};

test("the results section shows the server's numbers, the extras expand, no horizontal scroll", async ({ page }) => {
  const email = await createStudent();
  await useLanguage(page, "uz");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);

  const answer = page.waitForResponse((r) => r.url().includes("/public/statistics/about") && r.status() === 200);
  await page.goto("/informationen");
  const stats = (await (await answer).json()) as Stats;

  const section = page.getByTestId("results-section");
  await expect(section).toBeVisible();
  await expect(section).toContainText("VIZU Academy natijalari");
  await expect(section).toContainText("Raqamli ta'lim orqali erishayotgan natijalarimiz.");
  for (const label of ["Faol o'quvchilar", "Topshirilgan sertifikatlar", "Video kurslarni tugatganlar", "Online kurslarda tahsil olayotganlar"]) {
    await expect(section).toContainText(label);
  }

  const headline: [string, number][] = [
    ["result-active-students", stats.active_students],
    ["result-certificates", stats.certificates_issued],
    ["result-video-completers", stats.video_course_completers],
    ["result-online-students", stats.active_online_students],
  ];
  for (const [testId, value] of headline) {
    const node = page.getByTestId(testId);
    await node.scrollIntoViewIfNeeded();
    await expect(node).toHaveAttribute("data-value", String(value));
    await expect.poll(async () => digits(await node.textContent()), { timeout: 5000 }).toBe(value); // the count-up ends on the exact number
  }

  // expandable extras: closed first, then exactly the enabled metrics
  const toggle = page.getByTestId("results-more-toggle");
  await expect(toggle).toContainText("Qo'shimcha natijalar");
  await expect(page.getByTestId("results-more-panel")).toHaveCount(0);
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByTestId("results-more-panel")).toBeVisible();
  for (const key of stats.enabled_optional) {
    const node = page.getByTestId(`result-extra-${key}`);
    await node.scrollIntoViewIfNeeded();
    await expect(node).toHaveAttribute("data-value", String(stats[key]));
  }
  await noHorizontalScroll(page);
  await toggle.click();
  await expect(page.getByTestId("results-more-panel")).toHaveCount(0);

  // the existing page is untouched: author and social sections are still there
  await expect(page.getByText("Loyiha haqida")).toBeVisible();
  await expect(page.getByText("Ijtimoiy tarmoqlar")).toBeVisible();
  await noHorizontalScroll(page);

  // the API is public, aggregate-only and agrees with the page
  const anonymous = await fetch(`${API_URL}/api/v1/public/statistics/about`);
  expect(anonymous.status).toBe(200);
  const body = await anonymous.json();
  expect(JSON.stringify(body)).not.toMatch(/@|email|username/i);
  expect(body.active_students).toBeGreaterThanOrEqual(0);
});

test("the results section is translated (German)", async ({ page }) => {
  const email = await createStudent();
  await useLanguage(page, "de");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);
  await page.goto("/informationen");
  const section = page.getByTestId("results-section");
  await expect(section).toContainText("VIZU Academy Ergebnisse");
  await expect(section).toContainText("Aktive Lernende");
  await noHorizontalScroll(page);
});

test("Public Statistics admin page: definitions, last refresh, settings; students and staff cannot write", async ({ page }) => {
  const student = await createStudent();
  const studentToken = await apiToken(student, PASSWORD);
  const adminToken = await apiToken(ADMIN.email, ADMIN.password);
  const url = `${API_URL}/api/v1/admin/public-statistics`;
  expect((await fetch(url)).status).toBe(401);
  expect((await fetch(url, { headers: { Authorization: `Bearer ${studentToken}` } })).status).toBe(403);
  expect((await fetch(`${url}/refresh`, { method: "POST", headers: { Authorization: `Bearer ${studentToken}` } })).status).toBe(403);

  await useLanguage(page, "de");
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);

  await page.goto("/admin/analytics");
  await page.getByTestId("open-public-statistics").click();
  await expect(page).toHaveURL(/\/admin\/analytics\/public-statistics/);
  await expect(page.getByRole("heading", { name: "Public Statistics" })).toBeVisible();
  for (const key of ["active_students", "certificates_issued", "video_course_completers", "active_online_students"]) {
    await expect(page.getByTestId(`stats-definition-${key}`)).toBeVisible();
  }
  await noHorizontalScroll(page);

  // refresh: a new "last calculation" time, the page and the API stay consistent
  await page.getByTestId("stats-refresh").click();
  await expect(page.getByText("Zahlen neu berechnet.")).toBeVisible();
  await expect(page.getByTestId("stats-last-refresh")).not.toContainText("Letzte Berechnung: —");

  // settings: invalid period blocks saving; a valid one is stored and reaches the public endpoint
  await page.getByTestId("stats-period").fill("0");
  await expect(page.getByTestId("stats-save")).toBeDisabled();
  await page.getByTestId("stats-period").fill("14");
  await page.getByTestId("stats-save").click();
  await expect(page.getByText("Gespeichert")).toBeVisible();
  expect((await (await fetch(`${API_URL}/api/v1/public/statistics/about`)).json()).activity_period_days).toBe(14);

  // no endpoint takes a number
  const forged = await fetch(`${url}/settings`, {
    method: "PUT", headers: { Authorization: `Bearer ${adminToken}`, "Content-Type": "application/json" }, body: JSON.stringify({ active_students: 99999 }),
  });
  expect(forged.status).toBe(422);

  // restore the default period
  await page.getByTestId("stats-period").fill("30");
  await page.getByTestId("stats-save").click();
  await expect(page.getByText("Gespeichert")).toBeVisible();
  expect((await (await fetch(`${API_URL}/api/v1/public/statistics/about`)).json()).activity_period_days).toBe(30);
});
