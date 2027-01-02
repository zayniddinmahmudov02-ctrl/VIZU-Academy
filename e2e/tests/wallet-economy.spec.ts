import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, useLanguage } from "./helpers";

// VIZU Wallet economy on the local stack (never production): header chip, dashboard widget, the three wallet tabs, the reward table from the server,
// the educational Shop catalogue (no profile decorations), VC part payment (at most 50 %) at checkout, Olingan / Aktiv and the daily-login reward. Mobile (Pixel 7) and desktop run the same checks.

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

  test("header chip shows the real balance (no wallet card on the dashboard since 2026-12-23) and opens the wallet", async ({ page }) => {
    await expect(page.getByTestId("header-wallet")).toBeVisible();
    await expect(page.getByTestId("dashboard-wallet")).toHaveCount(0);
    await expect(page.getByTestId("header-wallet")).toContainText("0");
    await noHorizontalScroll(page);
    await page.getByTestId("header-wallet").click();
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

  test("/coin-shop leads to the Shop tab: educational products with the 50 % VC limit, and the looks on their own white cards", async ({ page }) => {
    await page.goto("/coin-shop");
    await expect(page).toHaveURL(/\/wallet\?tab=shop/);
    await expect(page.getByTestId("shop-page")).toBeVisible();
    await expect(page.getByTestId("shop-catalog")).toBeVisible();
    const goethe = page.locator('[data-testid="catalog-item"][data-key="product:goethe_a1"]');
    await expect(goethe).toBeVisible();
    await expect(goethe.getByTestId("catalog-price-uzs")).toContainText("29 000");
    await expect(goethe.getByTestId("catalog-vc-limit")).toContainText("145");  // half of 29 000 so'm = 145 VC, never the full price
    await expect(page.locator('[data-testid="catalog-item"][data-key="product:multilevel"]')).toBeVisible();
    await expect(page.getByTestId("shop-cat-BACKGROUND")).toHaveCount(0);
    await expect(page.getByTestId("shop-cat-FRAME")).toHaveCount(0);
    for (const group of ["FRAME", "BACKGROUND", "MENU_BACKGROUND"]) {
      await expect(page.getByTestId(`cosmetic-group-${group}`).getByTestId("cosmetic-card")).toHaveCount(4);
    }
    await expect(page.getByTestId("cosmetic-group-FRAME").getByTestId("cosmetic-label").first()).toHaveText("Avatar Frame");
    await expect(page.getByTestId("cosmetic-group-BACKGROUND").getByTestId("cosmetic-label").first()).toHaveText("Fon");
    await noHorizontalScroll(page);
    await page.getByTestId("catalog-my-products").click();
    await expect(page).toHaveURL(/\/my-products/);
    await expect(page.getByTestId("my-products-owned-empty")).toBeVisible();
    await page.getByTestId("my-products-tab-active").click();
    await expect(page.getByTestId("my-products-active-empty")).toBeVisible();
    await noHorizontalScroll(page);
  });
});

test.describe("VIZU Shop looks", () => {
  test("a frame, a background and a menu background are bought, switched on and drawn", async ({ page, isMobile }) => {
    const email = await createStudent();
    expect(await grantVc(email, 70)).toBeTruthy();
    await useLanguage(page, "uz");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/wallet?tab=shop");
    for (const group of ["FRAME", "BACKGROUND", "MENU_BACKGROUND"]) {
      const card = page.getByTestId(`cosmetic-group-${group}`).getByTestId("cosmetic-card").filter({ hasText: "Olmos" });
      await card.getByTestId("cosmetic-buy").click();
      await card.getByTestId("cosmetic-confirm-yes").click();
      await card.getByTestId("cosmetic-equip").click();
      await expect(card).toHaveAttribute("data-equipped", "1");
    }
    await expect(page.getByTestId("shop-balance")).toContainText("0");
    await noHorizontalScroll(page);
    await page.screenshot({ path: `test-results/cosmetic-shop-${isMobile ? "phone" : "desktop"}.png`, fullPage: true });
    if (isMobile) {
      await page.getByTestId("header-menu").click();
      await expect(page.locator("[data-drawer]")).toHaveAttribute("style", /linear-gradient/);
    } else {
      await expect(page.getByTestId("sidebar-card")).toHaveAttribute("data-background", "1");
    }
    await page.screenshot({ path: `test-results/cosmetic-menu-${isMobile ? "phone" : "desktop"}.png` });
    await page.goto("/dashboard");
    await expect(page.locator("main[data-fon='dark']")).toBeVisible();
    await expect(page.locator("main").getByTestId("cosmetic-effect")).toHaveCount(1);
    await expect(page.getByTestId("dashboard-welcome").locator("h1")).toHaveCSS("color", "rgb(255, 255, 255)");
    await noHorizontalScroll(page);
    await page.screenshot({ path: `test-results/cosmetic-dashboard-${isMobile ? "phone" : "desktop"}.png` });
    await page.goto("/kurse");
    await expect(page.locator("main[data-fon]")).toHaveCount(0);
    await page.goto("/settings");
    await expect(page.getByTestId("profile-header")).toHaveAttribute("data-background", "1");
    await expect(page.getByTestId("profile-header").getByTestId("framed-avatar")).toBeVisible();
    await page.screenshot({ path: `test-results/cosmetic-profile-${isMobile ? "phone" : "desktop"}.png` });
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
    await expect(page.getByTestId("header-wallet")).toContainText("2", { timeout: 15_000 });
    await page.reload();
    await expect(page.getByTestId("header-wallet")).toContainText("2");  // a reload the same day pays nothing more
    await expect(page.getByTestId("header-wallet")).not.toContainText("4");
  });

  test("a Goethe A1 order is part-paid with VC: at most half the price, the server refuses more, nothing is bought until approval", async ({ page }) => {
    expect((await admin("POST", "/reward-rules/official", { active: false })).status).toBe(200);  // exact numbers: no daily-login reward on top
    const email = await createStudent();
    if (!(await grantVc(email, 600))) test.skip(true, "this admin has no economy permission row on the local DB");
    await useLanguage(page, "uz");
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/purchases/mock-tests");
    await page.getByTestId("goethe-a1-buy").click();
    const modal = page.getByTestId("goethe-modal");
    await expect(modal.getByTestId("vc-part-pay")).toBeVisible();
    await expect(modal.getByTestId("vc-part-pay-balance")).toContainText("600");
    await modal.getByTestId("vc-part-pay-toggle").check();
    await expect(modal.getByTestId("vc-part-pay-amount")).toHaveValue("145");  // the maximum = half of 29 000 so'm
    await expect(modal.getByTestId("vc-part-pay-payable")).toContainText("14 500");
    await modal.getByTestId("vc-part-pay-amount").fill("300");  // more than half: the box keeps it at the limit
    await expect(modal.getByTestId("vc-part-pay-amount")).toHaveValue("145");
    await noHorizontalScroll(page);
    await modal.getByTestId("goethe-no-receipt").check();
    const yesterday = new Date(Date.now() - 24 * 3600 * 1000).toISOString().slice(0, 10);
    await modal.getByTestId("goethe-date").fill(yesterday);
    await modal.getByTestId("goethe-time").fill("10:00");
    await modal.getByTestId("goethe-submit").click();
    await expect(page.getByTestId("goethe-sent")).toBeVisible();

    await page.goto("/wallet");
    await expect(page.getByTestId("wallet-total")).toContainText("455");  // 600 - 145: debited at once, given back if the request is rejected / cancelled
    await page.goto("/my-products");
    await expect(page.getByTestId("my-products-owned-empty")).toBeVisible();  // a pending request is not bought yet
    await noHorizontalScroll(page);
  });

  test("the server refuses more than half the price in VC whatever the browser sends", async () => {
    const email = await createStudent();
    if (!(await grantVc(email, 600))) test.skip(true, "this admin has no economy permission row on the local DB");
    const token = await apiToken(email, PASSWORD);
    const yesterday = new Date(Date.now() - 24 * 3600 * 1000).toISOString().slice(0, 10);
    for (const vc of ["146", "290", "-5"]) {
      const form = new FormData();
      form.append("no_receipt", "true"); form.append("paid_date", yesterday); form.append("paid_time", "10:00"); form.append("vc_amount", vc);
      const res = await fetch(`${API_URL}/api/v1/vizu-pay/goethe-a1/orders`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: form });
      expect(res.status).toBe(422);
    }
    const quote = await (await fetch(`${API_URL}/api/v1/vizu-pay/goethe-a1/quote?vc_amount=290`, { headers: { Authorization: `Bearer ${token}` } })).json();
    expect(quote.vc.max_vc).toBe(145);
    expect(quote.payable_amount).toBe(14500);
    expect(quote.vc.full_payment_allowed).toBe(false);
  });

  test("no course can be paid completely with VC (server refusal)", async () => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    for (const code of ["A1", "B1", "ML_PREMIUM", "TEACHER_COURSE"]) {
      const res = await fetch(`${API_URL}/api/v1/coin/vc-courses/${code}/purchase`, {
        method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify({ idempotency_key: "e2e-key-12345", confirm: true }),
      });
      expect(res.status).toBe(403);
      expect(JSON.stringify(await res.json())).toContain("FULL_VC_PAYMENT_NOT_ALLOWED");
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