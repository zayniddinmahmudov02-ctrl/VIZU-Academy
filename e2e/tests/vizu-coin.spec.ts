import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, useLanguage } from "./helpers";

// VIZU Coin on the local stack: nobody gets VC automatically, the cash-out stays closed (default), the admin page works.
// Never run against production.

async function noHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
}

async function adminLogin(page: Page) {
  await useLanguage(page, "de");
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

test.describe("VIZU Coin student", () => {
  test.beforeEach(async ({ page }) => {
    const email = await createStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test("wallet starts empty (no automatic VC) and fits the screen", async ({ page }) => {
    await page.goto("/wallet");
    await expect(page.getByTestId("wallet-page")).toBeVisible();
    await expect(page.getByTestId("wallet-total")).toContainText("0");
    await noHorizontalScroll(page);
  });

  test("coin shop opens and fits the screen", async ({ page }) => {
    await page.goto("/coin-shop");
    await expect(page.getByTestId("shop-page")).toBeVisible();
    await noHorizontalScroll(page);
  });

  test("cash-out page only shows the closed notice, no form", async ({ page }) => {
    await page.goto("/wallet/withdraw");
    await expect(page.getByTestId("withdraw-closed")).toBeVisible();
    await expect(page.getByTestId("withdraw-form")).toHaveCount(0);
    await noHorizontalScroll(page);
  });

  test("the cash-out API refuses requests while disabled and reserves nothing", async () => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    const res = await fetch(`${API_URL}/api/v1/wallet/withdrawals`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ vc_amount: 10, payout_method: "bank", payout_account_id: "00000000-0000-4000-8000-000000000000", idempotency_key: "e2e-key-12345", accepted_terms: true }),
    });
    expect(res.status).toBe(403);
    expect(JSON.stringify(await res.json())).toContain("CASHOUT_DISABLED");
    const summary = await (await fetch(`${API_URL}/api/v1/wallet/summary`, { headers: { Authorization: `Bearer ${token}` } })).json();
    expect(summary.reserved ?? 0).toBe(0);
  });

  test("there is no user-to-user transfer route", async () => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    for (const path of ["/wallet/transfer", "/wallet/send", "/coin/transfer", "/coin/gift"]) {
      const res = await fetch(`${API_URL}/api/v1${path}`, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: "{}" });
      expect([404, 405]).toContain(res.status);
    }
  });

  test("a student cannot reach the economy admin API", async () => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    const res = await fetch(`${API_URL}/api/v1/admin/economy/dashboard`, { headers: { Authorization: `Bearer ${token}` } });
    expect([401, 403]).toContain(res.status);
  });
});

test.describe("VIZU Economy admin", () => {
  test("page loads, cash-out is closed, activation needs the typed phrase", async ({ page }) => {
    await adminLogin(page);
    await page.goto("/admin/economy");
    await expect(page.getByTestId("eco-admin")).toBeVisible();
    await expect(page.getByTestId("eco-dashboard")).toBeVisible();
    await noHorizontalScroll(page);

    await page.getByTestId("eco-tab-config").click();
    await expect(page.getByTestId("eco-cashout-state")).toContainText("GESCHLOSSEN");
    await expect(page.getByTestId("eco-readiness")).toBeVisible();
    await expect(page.getByTestId("eco-activate")).toBeDisabled();
    await page.getByTestId("eco-activate-phrase").fill("ENABLE CASHOUT");
    await page.getByTestId("eco-activate-reason").fill("E2E: nur Test, bleibt gesperrt");
    await expect(page.getByTestId("eco-activate")).toBeEnabled();
    await noHorizontalScroll(page);
  });

  test("tabs render without errors", async ({ page }) => {
    await adminLogin(page);
    await page.goto("/admin/economy");
    for (const id of ["wallets", "transactions", "rules", "packages", "purchases", "shop", "withdrawals", "risk", "reconciliation", "reports", "audit"]) {
      await page.getByTestId(`eco-tab-${id}`).click();
      await expect(page.getByTestId("eco-load-error")).toHaveCount(0);
    }
  });

  test("the guarded flag cannot be switched on through the settings endpoint", async () => {
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    const res = await fetch(`${API_URL}/api/v1/admin/economy/settings`, {
      method: "PUT",
      headers: { Authorization: `Bearer ${admin}`, "Content-Type": "application/json" },
      body: JSON.stringify({ values: { cashout_enabled: true } }),
    });
    expect(res.status).toBe(403);
    expect(JSON.stringify(await res.json())).toContain("USE_ACTIVATION_ENDPOINT");
  });
});
