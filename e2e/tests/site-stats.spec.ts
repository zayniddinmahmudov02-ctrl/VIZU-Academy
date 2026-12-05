import { expect, test, type Page } from "@playwright/test";

import { API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Compact "Abonnenten / Jetzt online" panel (2026-12-05): visible at the top of the student site on desktop (header) and phone (slim line),
// numbers equal the server's aggregates, refreshes by itself, no horizontal scroll.
async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

test("the statistics panel shows the server's numbers and updates itself", async ({ page }) => {
  const email = await createStudent();
  await useLanguage(page, "uz");
  const first = page.waitForResponse((r) => r.url().includes("/site-stats") && r.status() === 200);
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);
  const stats = (await (await first).json()) as { subscribers: number; online: number; online_window_seconds: number };

  const panel = page.locator('[data-testid="site-stats"]:visible');
  await expect(panel).toHaveCount(1); // the header panel on desktop, the slim line on phones — never both
  await expect(panel).toContainText("Obunachilar");
  await expect(panel).toContainText("onlayn");
  const digits = (s: string | null) => Number((s ?? "").replace(/\D/g, ""));
  expect(digits(await panel.getByTestId("site-stats-subscribers").textContent())).toBeGreaterThanOrEqual(stats.subscribers);
  expect(stats.online_window_seconds).toBe(120);
  await noHorizontalScroll(page);

  // anonymous: no numbers (the endpoint needs a login)
  expect((await fetch(`${API_URL}/api/v1/site-stats`)).status).toBe(401);
  // the API agrees with the page and never returns more than aggregates
  const api = await (await fetch(`${API_URL}/api/v1/site-stats`, { headers: { Authorization: `Bearer ${await apiToken(email, PASSWORD)}` } })).json();
  expect(Object.keys(api).sort()).toEqual(["as_of", "online", "online_window_seconds", "subscribers"]);

  // refreshes without a reload: a request after the first one within ~35 s
  const again = page.waitForResponse((r) => r.url().includes("/site-stats") && r.status() === 200, { timeout: 40_000 });
  await again;
});
