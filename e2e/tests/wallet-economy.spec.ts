import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, useLanguage } from "./helpers";

// VIZU Wallet economy on the local stack (never production): header chip, dashboard widget, the three wallet tabs, the reward table from the server,
// the shop with profile backgrounds / frames, paying a course with VC and the daily-login reward. Mobile (Pixel 7) and desktop run the same checks.

const OFFICIAL = { lesson_completed: 10, daily_login: 2, streak_7: 20, crossword_room_completed: 5, dictionary_words: 1, music_listening: 5, movie_completed: 20, modelltest_completed: 10,
  book_read: 4, checkers_match_completed: 3, battle_match_completed: 3, video_lesson_watched: 3, course_purchased: 20, mock_purchased: 20 };

async function noHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
}

async function admin(method: string, path: string, body?: unknown) {
  const token = await apiToken(ADMIN.email, ADMIN.password);
  const res = await fetch(`${API_URL}/api/v1/admin/economy${path}`, {
    method, headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined,
  });
  return { status: res.status, json: await res.json().catch(() => null) };
}

function userIdOf(token: string): string {
  return JSON.parse(Buffer.from(token.split(".")[1], "base64url").toString()).sub as string;
}

/** Gives a student VC the real way: the admin promotional credit (local stack). Returns false when the admin lacks the economy permission row. */
async function grantVc(email: string, amount: number): Promise<boolean> {
  const token = await apiToken(email, PASSWORD);
  const res = await admin("POST", `/wallets/${userIdOf(token)}/promo`, { amount, reason: "E2E wallet economy test", idempotency_key: `e2e-${Date.now()}-${Math.random().toString(16).slice(2)}` });
  return res.status === 200;
}

test.describe("VIZU Wallet student", () => {
  test.beforeEach(async ({ page }) => {
    const email = await createStudent();
    await useLanguage(page, "uz");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test("header chip and dashboard widget show the real balance and open the wallet", async ({ page }) => {
    await expect(page.getByTestId("header-wallet")).toBeVisible();
    await expect(page.getByTestId("dashboard-wallet")).toBeVisible();
    await expect(page.getByTestId("dashboard-wallet-total")).toContainText("0");
    await noHorizontalScroll(page);
    await page.getByTestId("dashboard-wallet-open").click();
    await expect(page).toHaveURL(/\/wallet/);
    await expect(page.getByTestId("wallet-total")).toContainText("0");
    await expect(page.getByTestId("wallet-total-uzs")).toContainText("0");
    await expect(page.getByTestId("wallet-rate-note")).toContainText("1 VC = 100");
    await noHorizontalScroll(page);
    await page.goto("/dashboard");
    await page.getByTestId("header-wallet").click();
    await expect(page).toHaveURL(/\/wallet/);
  });

  test("the three tabs live in the URL", async ({ page }) => {
    await page.goto("/wallet");
    await expect(page.getByTestId("wallet-tabs").getByRole("tab")).toHaveCount(3);
    await page.getByTestId("wallet-tab-how").click();
    await expect(page).toHaveURL(/tab=how/);
    await expect(page.getByTestId("wallet-how")).toBeVisible();
    await page.getByTestId("wallet-tab-shop").click();
    await expect(page).toHaveURL(/tab=shop/);
    await expect(page.getByTestId("shop-page")).toBeVisible();
    await page.getByTestId("wallet-tab-balance").click();
    await expect(page.getByTestId("wallet-balances")).toBeVisible();
    await noHorizontalScroll(page);
  });

  test("the history has type and date filters", async ({ page }) => {
    await page.goto("/wallet");
    await expect(page.getByTestId("coin-history")).toBeVisible();
    await page.getByTestId("coin-kind-reward").click();
    await page.getByTestId("coin-date-from").fill("2020-01-01");
    await page.getByTestId("coin-date-to").fill("2099-01-01");
    await expect(page.getByTestId("coin-history-empty")).toBeVisible();
    await page.getByTestId("coin-date-reset").click();
    await noHorizontalScroll(page);
  });

  test("Qanday ishlaydi? shows the exact reward table from the server", async ({ page }) => {
    await page.goto("/wallet?tab=how");
    const rows = page.getByTestId("reward-row");
    await expect(rows).toHaveCount(14);
    for (const [event, amount] of Object.entries(OFFICIAL)) {
      await expect(page.locator(`[data-testid="reward-row"][data-event="${event}"] [data-testid="reward-amount"]`)).toHaveText(`+${amount} VC`);
    }
    await expect(page.getByTestId("how-rules")).toContainText("Mock");
    await noHorizontalScroll(page);
  });

  test("/coin-shop leads to the Shop tab; backgrounds cost 30 VC, frames 10 VC; no VC means no purchase", async ({ page }) => {
    await page.goto("/coin-shop");
    await expect(page).toHaveURL(/\/wallet\?tab=shop/);
    await expect(page.getByTestId("shop-page")).toBeVisible();
    await page.getByTestId("shop-cat-BACKGROUND").click();
    await expect(page.getByTestId("shop-product")).toHaveCount(7);
    await expect(page.getByTestId("shop-product").first()).toContainText("30 VC");
    await expect(page.getByTestId("shop-price-uzs").first()).toContainText("3 000");
    await expect(page.getByTestId("shop-buy").first()).toBeDisabled();
    await expect(page.getByTestId("shop-insufficient").first()).toBeVisible();
    await page.getByTestId("shop-preview-toggle").first().click();
    await expect(page.getByTestId("cosmetic-preview").first()).toBeVisible();
    await noHorizontalScroll(page);
    await page.getByTestId("shop-cat-FRAME").click();
    await expect(page.getByTestId("shop-product")).toHaveCount(8);
    await expect(page.getByTestId("shop-product").first()).toContainText("10 VC");
    await noHorizontalScroll(page);
  });
});

test.describe("VIZU Wallet purchases and rewards", () => {
  test.afterAll(async () => {
    await admin("POST", "/reward-rules/official", { active: false });
    for (const code of ["A1"]) await admin("PUT", `/vc-courses/${code}`, { enabled: false });
  });

  test("the first visit of the day pays 2 VC once the official rules are on", async ({ page }) => {
    expect((await admin("POST", "/reward-rules/official", { active: true })).status).toBe(200);
    const email = await createStudent();
    await useLanguage(page, "uz");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByTestId("dashboard-wallet-total")).toContainText("2", { timeout: 15_000 });
    await page.reload();
    await expect(page.getByTestId("dashboard-wallet-total")).toContainText("2");  // a reload the same day pays nothing more
    await expect(page.getByTestId("dashboard-wallet-total")).not.toContainText("4");
  });

  test("a course is paid with VC after an explicit confirmation; a shop frame is bought and switched on", async ({ page }) => {
    expect((await admin("POST", "/reward-rules/official", { active: false })).status).toBe(200);  // exact numbers: no daily-login reward on top
    expect((await admin("PUT", "/vc-courses/A1", { enabled: true })).status).toBe(200);
    const email = await createStudent();
    if (!(await grantVc(email, 600))) test.skip(true, "this admin has no economy permission row on the local DB");
    await useLanguage(page, "uz");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/wallet?tab=shop");
    const course = page.locator('[data-testid="vc-course"][data-code="A1"]');
    await expect(course).toBeVisible();
    await expect(course.getByTestId("vc-course-price")).toContainText("490");
    await expect(course.getByTestId("vc-course-after")).toContainText("110");
    await course.getByTestId("vc-course-buy").click();
    await expect(course.getByTestId("vc-course-confirm")).toContainText("49 000");
    await course.getByTestId("vc-course-confirm-yes").click();
    await expect(page.getByTestId("shop-notice")).toBeVisible();
    await expect(page.getByTestId("shop-balance")).toContainText("110");
    await expect(course.getByTestId("vc-course-buy")).toHaveCount(0);
    await noHorizontalScroll(page);

    await page.getByTestId("shop-cat-FRAME").click();
    const gold = page.getByTestId("shop-product").filter({ hasText: "Gold" }).first();
    await gold.getByTestId("shop-buy").click();
    await gold.getByTestId("shop-confirm-yes").click();
    await expect(page.getByTestId("shop-balance")).toContainText("100");
    await expect(gold.getByTestId("shop-buy")).toBeDisabled();  // one per student
    await page.getByTestId("shop-equip").first().click();
    await expect(page.locator('[data-testid="shop-item"][data-equipped="1"]')).toHaveCount(1);
    await page.goto("/profile");
    await expect(page.getByTestId("framed-avatar").first()).toBeVisible();
    await noHorizontalScroll(page);
  });

  test("a course that is not VC-enabled cannot be bought with VC (server refusal)", async () => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    for (const code of ["B1", "ML_PREMIUM", "TEACHER_COURSE"]) {
      const res = await fetch(`${API_URL}/api/v1/coin/vc-courses/${code}/purchase`, {
        method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify({ idempotency_key: "e2e-key-12345", confirm: true }),
      });
      expect(res.status).toBe(403);
      expect(JSON.stringify(await res.json())).toContain("VC_NOT_ALLOWED");
    }
  });
});

test.describe("VIZU Wallet admin", () => {
  test.afterAll(async () => { await admin("POST", "/reward-rules/official", { active: false }); await admin("PUT", "/vc-courses/A1", { enabled: false }); });

  test("official rules switch, reward history, CSV and the VC course flag work in the admin UI", async ({ page }) => {
    await useLanguage(page, "de");
    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/economy");
    await page.getByTestId("eco-tab-rules").click();
    await page.getByTestId("eco-official-on").click();
    await expect(page.getByTestId("eco-rules")).toContainText("Offizielle Regeln eingeschaltet");
    await expect(page.getByTestId("eco-reward-events")).toBeVisible();
    await expect(page.getByTestId("eco-load-error")).toHaveCount(0);
    await page.getByTestId("eco-official-off").click();
    await expect(page.getByTestId("eco-rules")).toContainText("Offizielle Regeln ausgeschaltet");
    await noHorizontalScroll(page);

    await page.getByTestId("eco-tab-shop").click();
    await expect(page.getByTestId("eco-vc-courses")).toContainText("A1");
    await page.getByTestId("eco-vc-course-toggle").first().click();
    await expect(page.getByTestId("eco-shop")).toContainText("VC-Zahlung eingeschaltet");
    await page.getByTestId("eco-vc-course-toggle").first().click();
    await expect(page.getByTestId("eco-shop")).toContainText("VC-Zahlung ausgeschaltet");

    // product picture upload: the server re-encodes it and returns a URL that is put into the form
    const png = await page.evaluate(() => { const c = document.createElement("canvas"); c.width = 96; c.height = 96; const g = c.getContext("2d")!; g.fillStyle = "#1e3a8a"; g.fillRect(0, 0, 96, 96); return c.toDataURL("image/png").split(",")[1]; });
    await page.getByTestId("eco-product-image-file").setInputFiles({ name: "produkt.png", mimeType: "image/png", buffer: Buffer.from(png, "base64") });
    await expect(page.getByTestId("eco-product-image")).toHaveValue(/\/api\/v1\/coin-shop\/image\/[0-9a-f]{32}\.webp$/);
    await page.getByTestId("eco-tab-reports").click();
    await expect(page.getByTestId("eco-csv-rewards")).toBeVisible();
    const download = page.waitForEvent("download");
    await page.getByTestId("eco-csv-rewards").click();
    expect((await download).suggestedFilename()).toBe("vc-rewards.csv");
  });
});