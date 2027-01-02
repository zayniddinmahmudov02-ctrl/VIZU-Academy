import { expect, test, type Page } from "@playwright/test";

import { ADMIN, PASSWORD, createStudent, loginViaForm } from "./helpers";

// Purchase page ("Xarid qilish"), packages, A1–C1 warning, no promo request anywhere, four interface languages, admin packages +
// payments tabs. Local stack only.

async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

// the login form is German (helpers.loginViaForm): switch the interface language only after signing in
async function setLang(page: Page, lang: "uz" | "de" | "en" | "ru" | "tr") {
  await page.evaluate((l) => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: l }, version: 0 })), lang);
  await page.reload();
}

async function adminLogin(page: Page) {
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

test.describe.serial("purchase", () => {
  let student = "";

  test("packages, coming soon and the A1–C1 warning (uz)", async ({ page }, info) => {
    student = await createStudent();
    await loginViaForm(page, student, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await setLang(page, "uz");
    await page.goto("/purchases/video-courses");
    await expect(page.getByRole("heading", { name: "Sotuv bo'limi" })).toBeVisible();
    // "Promo so'rovi" was removed: neither the request box nor the request list
    await expect(page.locator('[data-offer="A1_C1"]')).toBeVisible();
    await expect(page.getByTestId("course-promo-request")).toHaveCount(0);
    await expect(page.getByTestId("promo-requests")).toHaveCount(0);
    // the selected tab: white text on the blue pill (the global `a { color: inherit }` used to win over text-white)
    await expect(page.getByTestId("purchase-tab-video")).toHaveCSS("color", "rgb(255, 255, 255)");

    for (const code of ["B2", "C1", "B2_C1"]) {
      const card = page.locator(`[data-offer="${code}"]`);
      await expect(card.getByTestId("offer-coming-soon")).toContainText("Tez orada");
      await expect(card.getByTestId("offer-buy")).toHaveCount(0);
    }
    await expect(page.locator('[data-offer="B1"]')).toContainText("100.000");
    await expect(page.locator('[data-offer="B1"] [data-testid="offer-duration"]')).toContainText("2 oylik");
    await expect(page.locator('[data-offer="A1_B1"]')).toContainText("200.000");
    await expect(page.locator('[data-offer="A1_C1"]')).toContainText("400.000");
    await expect(page.locator('[data-offer="A1_C1"] [data-testid="offer-later-note"]')).toBeVisible();
    await noHorizontalScroll(page);
    await page.screenshot({ path: `test-results/purchase-${info.project.name}.png`, fullPage: true });

    // A1–C1: warning first, cancel closes it, confirm opens the checkout
    await page.locator('[data-offer="A1_C1"]').getByTestId("offer-buy").click();
    await expect(page.getByTestId("package-warning")).toContainText("B2 va C1 kurslari platformaga qo'shilishi bilan");
    await page.getByTestId("package-warning-cancel").click();
    await expect(page.getByTestId("package-warning")).toHaveCount(0);
    await page.locator('[data-offer="A1_C1"]').getByTestId("offer-buy").click();
    await page.getByTestId("package-warning-confirm").click();
    await expect(page.getByRole("dialog")).toContainText("A1 → C1");
    await expect(page.getByRole("dialog")).toContainText("400.000 UZS");
  });

  test("admin: packages, payments tabs without Telegram and without promo requests", async ({ page, isMobile }) => {
    test.skip(isMobile, "admin checks run on desktop");
    await adminLogin(page);
    await page.goto("/admin/angebote");
    await expect(page.getByTestId("package-row-B1")).toContainText("100.000 UZS");
    await expect(page.getByTestId("package-row-B1")).toContainText("60 Tage");
    await expect(page.getByTestId("package-row-B2_C1")).toContainText("Bald verfügbar");
    await page.getByTestId("package-edit-A1_C1").click();
    await expect(page.getByTestId("package-price")).toHaveValue("400000");
    await page.getByRole("button", { name: "Abbrechen" }).click();

    await page.goto("/admin/payments");
    await expect(page.getByRole("tab", { name: "Telegram" })).toHaveCount(0);
    // the sections of Admin -> Payments
    for (const tab of ["Overview", "Payment Requests", "Course Payments", "Multilevel Modelltest Payments", "Promo Codes",
      "Purchase History", "Payment Settings"]) {
      await expect(page.getByRole("tab", { name: tab, exact: true })).toBeVisible();
    }
    await expect(page.getByTestId("discount-stats-tab")).toBeVisible(); // the discount figures are part of the overview
    await expect(page.getByRole("tab", { name: "Promo Requests" })).toHaveCount(0);
    await page.screenshot({ path: "test-results/purchase-admin.png", fullPage: true });
  });

  test("five interface languages", async ({ page, isMobile }) => {
    test.skip(isMobile, "sidebar language control is on desktop");
    student ||= await createStudent(); // also when run on its own
    await loginViaForm(page, student, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await setLang(page, "uz");
    const nav = page.locator("aside");
    // the purchase center is a dashboard tile (no sidebar entry any more); "Xarid qilish" / "Angebote" no longer exist in the menu
    await expect(nav.getByRole("link", { name: "Xarid qilish" })).toHaveCount(0);
    const tile = page.locator('[data-testid="dashboard-hub"] [data-card="purchase"] h3');
    await expect(tile).toHaveText("Sotuv bo'limi");
    const choose = async (code: string) => {
      await nav.getByTestId("language-menu-button").click();
      await nav.getByTestId("language-menu-list").locator(`button[data-lang="${code}"]`).click();
    };
    for (const [code, label] of [["en", "Purchase center"], ["ru", "Центр покупок"], ["tr", "Satın alma merkezi"], ["de", "Kauf-Center"]] as const) {
      await choose(code);
      await expect(tile).toHaveText(label);
    }
    await choose("ru");
    await page.goto("/purchases/video-courses");
    await expect(page.getByRole("heading", { name: "Центр покупок" })).toBeVisible();
    await page.screenshot({ path: "test-results/purchase-ru.png", fullPage: true });
  });
});
