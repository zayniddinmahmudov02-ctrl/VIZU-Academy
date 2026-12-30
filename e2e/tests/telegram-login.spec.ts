import { expect, test } from "@playwright/test";

import { API_URL, PASSWORD, createStudent, loginViaForm, useLanguage } from "./helpers";

/**
 * Sign-in through the Telegram bot and the two sign-in pages (2026-12-30) — local stack only, the bot is played by the test.
 * Backend env: TELEGRAM_LOGIN_SECRET=<E2E_BOT_SECRET>, PHONE_VERIFICATION_REQUIRED=false. No request ever leaves the machine (t.me is aborted).
 */

const BOT_SECRET = process.env.E2E_BOT_SECRET ?? "e2e-bot-secret";
const IDENTIFIER = "Elektron pochta yoki +998 90 123 45 67";

/** What the bot does after the visitor wrote a name; returns the one-time code of the address it sends back. */
async function botLink(telegramId: number, name: string): Promise<string> {
  const res = await fetch(`${API_URL}/api/v1/auth/telegram-bot/link`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Vizu-Bot-Secret": BOT_SECRET },
    body: JSON.stringify({ telegram_id: telegramId, username: null, name }),
  });
  expect(res.status, await res.clone().text()).toBe(200);
  return new URL((await res.json()).url).hash.slice(1);
}

const noScroll = async (page: import("@playwright/test").Page) =>
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);

test.beforeEach(async ({ page }) => {
  await useLanguage(page, "de"); // the sign-in pages stay Uzbek
  await page.context().route(/t\.me/, (route) => route.abort());
});

test("login and registration are two pages with a switch on top, Telegram button and the penguin", async ({ page }) => {
  await page.goto("/login?next=%2Fsettings");
  await expect(page.getByTestId("auth-tab-login")).toHaveAttribute("aria-current", "page");
  await expect(page.getByTestId("telegram-login")).toHaveAttribute("href", "https://t.me/vizu_academy_bot?start=login");
  await expect(page.getByTestId("telegram-login")).toContainText("Telegram orqali kirish");
  await expect(page.getByTestId("vizu-penguin").first()).toBeVisible();
  await noScroll(page);

  await page.getByTestId("auth-tab-register").click();
  await expect(page).toHaveURL(/\/register\?next=%2Fsettings/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Saytga yangi ro'yxatdan o'ting");
  await expect(page.getByTestId("auth-tab-register")).toHaveAttribute("aria-current", "page");
  await expect(page.getByTestId("vizu-penguin").first()).toBeVisible();
  await expect(page.getByTestId("register-phone-field")).toHaveCount(0);
  await expect(page.locator("main")).toHaveAttribute("lang", "uz");
  await noScroll(page);
});

test("the bot's link signs in under the written name, once", async ({ page, browser }) => {
  const code = await botLink(800_000_000 + Math.floor(Math.random() * 100_000_000), "Dilnoza");
  await page.goto(`/login/telegram#${code}`);
  await expect(page.getByTestId("telegram-link-hello")).toHaveText("Salom, Dilnoza!");
  await noScroll(page);
  await page.getByTestId("telegram-link-confirm").click();
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page).not.toHaveURL(/#/);

  const other = await browser.newContext();
  const again = await other.newPage();
  await again.goto(`/login/telegram#${code}`);
  await expect(again.getByRole("alert").first()).toContainText("Botdan yangi havola oling.");
  await expect(again.getByTestId("telegram-link-new")).toHaveAttribute("href", "https://t.me/vizu_academy_bot?start=login");
  await other.close();
});

test("an address without a code is refused", async ({ page }) => {
  await page.goto("/login/telegram");
  await expect(page.getByRole("alert").first()).toContainText("Botdan yangi havola oling.");
});

test("phone verification is gone: /verify-phone leads on, Settings has no card", async ({ page }) => {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/verify-phone");
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/settings");
  await expect(page).toHaveURL(/\/settings/);
  await expect(page.getByTestId("settings-phone-verification")).toHaveCount(0);
});

test("registration with the form needs no verification", async ({ page }) => {
  await page.goto("/register");
  await page.getByPlaceholder("Ism", { exact: true }).fill("Ali");
  await page.getByPlaceholder("Familiya", { exact: true }).fill("Valiyev");
  await page.getByPlaceholder(IDENTIFIER).fill(`tg-reg-${Date.now()}@example.com`);
  await page.getByPlaceholder("Parol", { exact: true }).fill(PASSWORD);
  await page.getByPlaceholder("Parolni qayta kiriting").fill(PASSWORD);
  await page.getByRole("button", { name: "Hisob yaratish" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
});

test("the Android app opened with the bot's link goes to the sign-in, once", async ({ page }) => {
  const code = await botLink(800_000_000 + Math.floor(Math.random() * 100_000_000), "Sardor");
  await page.addInitScript((c) => {
    const app = { getLaunchUrl: async () => ({ url: `${window.location.origin}/login/telegram#${c}` }), addListener: () => ({ remove: () => {} }) };
    (window as unknown as { Capacitor: unknown }).Capacitor = { isNativePlatform: () => true, getPlatform: () => "android", Plugins: { App: app } };
  }, code);
  await page.goto("/register");
  await expect(page.getByTestId("telegram-link-hello")).toHaveText("Salom, Sardor!");
  await page.getByTestId("telegram-link-confirm").click();
  // the launch link is still readable after the full load: it must not be opened a second time
  await expect(page).toHaveURL(/\/dashboard/);
  await page.waitForTimeout(1500);
  await expect(page).toHaveURL(/\/dashboard/);
});
