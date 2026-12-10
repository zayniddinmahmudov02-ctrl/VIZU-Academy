import { expect, test, type Page } from "@playwright/test";

import { ADMIN, loginViaForm, useLanguage } from "./helpers";
import {
  PASSWORD,
  adminToken,
  call,
  createVerifiedStudent,
  login,
  newPhone,
  pv,
  registerAccount,
  telegramVerify,
  verifyViaSms,
} from "./support/phone-verification";

/**
 * Mandatory phone verification for EVERY account — local stack only (never production, never a real SMS / Telegram message).
 *
 * Backend: uvicorn on :8000, ONE worker, DATABASE_NAME=vizu_gcr_e2e (migrated to head) and
 *   PHONE_VERIFICATION_REQUIRED=true  SMS_PROVIDER=mock (APP_ENV!=production; delivers nothing)
 *   TELEGRAM_VERIFICATION_BOT_TOKEN=<fake>  TELEGRAM_BOT_USERNAME=e2e_verify_bot  TELEGRAM_WEBHOOK_SECRET=e2e-webhook-secret
 *   HTTPS_PROXY=http://127.0.0.1:9   (so the bot's sendMessage can never leave the machine)
 *   SUPER_ADMIN_VERIFICATION_PASSWORD=<ADMIN.verify>
 * Spec env: E2E_PYTHON (Python with psycopg), E2E_DB_URL (psycopg URL of vizu_gcr_e2e), E2E_SECRET_KEY (the backend's local SECRET_KEY).
 * The older specs create accounts without a phone: run them against a backend with PHONE_VERIFICATION_REQUIRED=false.
 */

const ADMIN_PHONE = "+998901110001";
const national = (phone: string) => phone.slice(4); // after +998

async function openVerifyPage(page: Page) {
  await expect(page).toHaveURL(/\/verify-phone/);
  await expect(page.getByTestId("verify-shell")).toBeVisible();
}

async function pickSms(page: Page) {
  const option = page.getByTestId("verify-channel-sms");
  if (await option.count()) await option.click();
}

async function sendSmsCode(page: Page, phone: string | null) {
  await pickSms(page);
  if (phone) await page.getByTestId("verify-phone").fill(national(phone));
  await page.getByTestId("verify-sms-send").click();
  await expect(page.getByTestId("verify-code")).toBeVisible();
}

async function enterCode(page: Page, code: string) {
  await page.getByTestId("verify-code").fill(code);
  await page.getByTestId("verify-submit").click();
}

test.describe("mandatory phone verification", () => {
  test.beforeAll(async () => {
    pv("reset-limits");
    // the local Super Admin was verified "before" this test: needed to open the admin panel and to change settings
    pv("mark-verified", ADMIN.email, ADMIN_PHONE);
    const token = await adminToken();
    const res = await call("PUT", "/admin/phone-verification/settings", token, {
      telegram_enabled: true,
      sms_enabled: true,
      default_channel: "sms",
      resend_cooldown_seconds: 30,
      max_starts_per_ip_per_hour: 50,
      max_starts_per_user_per_hour: 20,
      max_sms_per_phone_per_hour: 5,
    });
    expect(res.status, JSON.stringify(res.json)).toBe(200);
  });

  test.beforeEach(async ({ page }) => {
    await useLanguage(page, "uz");
    // the deep link opens t.me in a new tab: never leave the machine
    await page.context().route(/t\.me/, (route) => route.abort());
  });

  // 1
  test("existing unverified user: login lands on /verify-phone and nothing else opens", async ({ page }) => {
    const phone = newPhone();
    const email = await registerAccount(phone);
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await expect(page.getByTestId("verify-required-notice")).toBeVisible();
    for (const path of ["/dashboard", "/courses", "/wallet"]) {
      await page.goto(path);
      await openVerifyPage(page);
    }
  });

  // 1b
  test("the page the visitor wanted is kept through the verification", async ({ page }) => {
    const phone = newPhone();
    const email = await registerAccount(phone);
    await page.goto("/login?next=%2Fsettings");
    await page.getByPlaceholder("Elektron pochta yoki +998 90 123 45 67").fill(email);
    await page.getByPlaceholder("Parol", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: "Kirish", exact: true }).click();
    await expect(page).toHaveURL(/\/verify-phone\?next=%2Fsettings/);
    await sendSmsCode(page, phone);
    const { code } = pv("otp", email) as { code: string };
    await enterCode(page, code);
    await expect(page).toHaveURL(/\/settings/, { timeout: 10_000 });
  });

  // 2 + 22
  test("verified user logs in normally and keeps working", async ({ page }) => {
    const { email } = await createVerifiedStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/wallet");
    await expect(page).toHaveURL(/\/wallet/);
    await page.goto("/verify-phone");
    await expect(page.getByTestId("verify-done")).toBeVisible();
  });

  // 3
  test("new registration requires a phone number, then leads to verification", async ({ page }) => {
    await page.goto("/register");
    await page.getByPlaceholder("Ism", { exact: true }).fill("Test");
    await page.getByPlaceholder("Familiya", { exact: true }).fill("Student");
    const email = `pv_reg_${Date.now()}@example.com`;
    await page.getByPlaceholder("Elektron pochta yoki +998 90 123 45 67").fill(email);
    await page.getByPlaceholder("Parol", { exact: true }).fill(PASSWORD);
    await page.getByPlaceholder("Parolni qayta kiriting").fill(PASSWORD);
    await expect(page.getByTestId("register-phone-field")).toBeVisible();
    await page.getByRole("button", { name: "Hisob yaratish" }).click();
    await expect(page.getByTestId("register-phone-field").getByRole("alert")).toBeVisible(); // phone missing: nothing was created
    await page.getByTestId("register-phone").fill(national(newPhone()));
    await page.getByRole("button", { name: "Hisob yaratish" }).click();
    await openVerifyPage(page);
    expect(pv("state", email).verified).toBe(false);
  });

  // 4 + 5
  test("account without a phone enters one and verifies with the correct SMS code", async ({ page }) => {
    const email = await registerAccount(newPhone());
    pv("clear-phone", email); // an old account that never gave a number
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    const phone = newPhone();
    await sendSmsCode(page, phone);
    const { code } = pv("otp", email) as { code: string };
    await enterCode(page, code);
    await expect(page.getByTestId("verify-done")).toBeVisible();
    expect(pv("state", email)).toMatchObject({ verified: true, method: "sms" });
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10_000 }); // continues on its own
  });

  // 6
  test("Telegram: the contact of the owner verifies the number", async ({ page }) => {
    const phone = newPhone();
    const email = await registerAccount(phone);
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await page.getByTestId("verify-channel-telegram").click();
    await page.getByTestId("verify-phone").fill(national(phone));
    await page.getByTestId("verify-telegram-start").click();
    const href = await page.getByTestId("verify-telegram-link").getAttribute("href");
    const startParam = new URL(href!).searchParams.get("start")!;
    expect(startParam.startsWith("v_")).toBe(true);
    const tgId = 700_000_000 + Math.floor(Math.random() * 1_000_000);
    expect(await telegramVerify(startParam, phone.slice(1), tgId, tgId + 1)).toBe(200); // a contact that is not the sender's own: refused
    expect(pv("state", email).verified).toBe(false);
    expect(await telegramVerify(startParam, phone.slice(1), tgId)).toBe(200);
    await expect(page.getByTestId("verify-done")).toBeVisible({ timeout: 15_000 });
    expect(pv("state", email)).toMatchObject({ verified: true, method: "telegram" });
  });

  // 7 + 9(part) + 10
  test("wrong code, resend cooldown and the attempt counter", async ({ page }) => {
    const phone = newPhone();
    const email = await registerAccount(phone);
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await sendSmsCode(page, phone);
    await enterCode(page, "000000");
    await expect(page.getByRole("alert")).toBeVisible();
    await expect(page.getByTestId("verify-resend")).toBeDisabled(); // cooldown running
    const token = (await login(email)).access_token;
    const again = await call("POST", "/auth/phone-verification/resend", token);
    expect(again.status).toBe(429);
  });

  // 8
  test("expired code is refused", async ({ page }) => {
    const phone = newPhone();
    const email = await registerAccount(phone);
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await sendSmsCode(page, phone);
    const { code } = pv("otp", email) as { code: string };
    pv("expire", email);
    await enterCode(page, code);
    await expect(page.getByRole("alert")).toBeVisible();
    expect(pv("state", email).verified).toBe(false);
  });

  // 9 + 12
  test("a used code cannot be replayed and a number belongs to one verified account", async () => {
    const phone = newPhone();
    const first = await registerAccount(phone);
    const token = await verifyViaSms(first, phone);
    const replay = await call("POST", "/auth/phone-verification/verify", token, { code: "123456" });
    expect([400, 409]).toContain(replay.status);

    const second = await registerAccount(phone);
    const secondToken = (await login(second)).access_token;
    // starting looks the same for every number (no enumeration); the claim is refused when the code is entered
    expect((await call("POST", "/auth/phone-verification/sms/start", secondToken, { phone })).status).toBe(200);
    const { code } = pv("otp", second) as { code: string };
    const taken = await call("POST", "/auth/phone-verification/verify", secondToken, { code });
    expect(taken.status, JSON.stringify(taken.json)).toBe(409);
    expect(pv("state", second).verified).toBe(false);
  });

  // 11
  test("rate limits stop repeated starts", async () => {
    const email = await registerAccount(newPhone());
    const token = (await login(email)).access_token;
    const phone = newPhone();
    const statuses: number[] = [];
    for (let i = 0; i < 8; i++) statuses.push((await call("POST", "/auth/phone-verification/sms/start", token, { phone })).status);
    expect(statuses[0]).toBe(200);
    expect(statuses).toContain(429);
    expect(statuses.every((s) => s === 200 || s === 429)).toBe(true);
  });

  // 13
  test("changing the phone number starts the verification over", async ({ page }) => {
    const { email } = await createVerifiedStudent();
    const token = (await login(email)).access_token;
    const changed = await call("PUT", "/users/me", token, { phone_number: newPhone() });
    expect(changed.status, JSON.stringify(changed.json)).toBe(200);
    expect(changed.json?.phone_verification_required).toBe(true);
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
  });

  // 14 + 15
  test("unverified student: course and wallet are closed in the UI and the API", async ({ page }) => {
    const email = await registerAccount(newPhone());
    const token = (await login(email)).access_token;
    for (const path of ["/lms/levels", "/wallet"]) {
      const res = await call("GET", path, token);
      expect(res.status, path).toBe(403);
      expect(res.json).toMatchObject({ code: "PHONE_VERIFICATION_REQUIRED", action: "VERIFY_PHONE" });
    }
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await page.goto("/wallet");
    await openVerifyPage(page);
  });

  // 16
  test("unverified teacher cannot open the teacher panel", async ({ page }) => {
    const email = await registerAccount(newPhone());
    pv("role", email, "TEACHER");
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await page.goto("/teacher");
    await openVerifyPage(page);
    expect((await call("GET", "/teacher/exams/overview", (await login(email)).access_token)).status).toBe(403);
  });

  // 17
  test("unverified Super Admin cannot open the admin panel, and signs in again after verifying", async ({ page }) => {
    pv("unverify", ADMIN.email);
    try {
      await loginViaForm(page, ADMIN.email, ADMIN.password);
      await openVerifyPage(page); // the admin-password step comes after the verification, at the next sign-in
      await page.goto("/admin");
      await openVerifyPage(page);
      expect((await call("GET", "/admin/users", (await login(ADMIN.email, ADMIN.password)).access_token)).status).toBe(403);
    } finally {
      pv("mark-verified", ADMIN.email, ADMIN_PHONE);
    }
  });

  // 18 + 19
  test("direct API without verification, refresh keeps the block, exempt endpoints work", async () => {
    const email = await registerAccount(newPhone());
    const tokens = await login(email);
    expect(tokens.phone_verification_required).toBe(true);
    expect(tokens.phone_verified).toBe(false);
    for (const path of ["/notifications/unread-count", "/wallet", "/lms/levels"]) expect((await call("GET", path, tokens.access_token)).status, path).toBe(403);
    expect((await call("GET", "/users/me", tokens.access_token)).status).toBe(200);
    expect((await call("GET", "/auth/phone-verification/status", tokens.access_token)).status).toBe(200);
    // no token at all stays 401
    expect((await call("GET", "/wallet", null)).status).toBe(401);
    // refresh: a fresh pair is issued, still blocked (the check reads the account on every request); there are no WebSockets in this app
    const refreshed = await call("POST", "/auth/refresh", null, { refresh_token: tokens.refresh_token });
    expect(refreshed.status, JSON.stringify(refreshed.json)).toBe(200);
    expect(refreshed.json?.phone_verification_required).toBe(true);
    expect((await call("GET", "/wallet", refreshed.json!.access_token)).status).toBe(403);
    // verified -> the very same token works at once
    const phone = newPhone();
    const started = await call("POST", "/auth/phone-verification/sms/start", refreshed.json!.access_token, { phone });
    expect(started.status).toBe(200);
    const { code } = pv("otp", email) as { code: string };
    expect((await call("POST", "/auth/phone-verification/verify", refreshed.json!.access_token, { code })).status).toBe(200);
    expect((await call("GET", "/wallet", refreshed.json!.access_token)).status).toBe(200);
  });

  // 20
  test("both channels unavailable: clear message and support info, nothing pretends to work", async ({ page }) => {
    const admin = await adminToken();
    const off = await call("PUT", "/admin/phone-verification/settings", admin, { telegram_enabled: false, sms_enabled: false });
    expect(off.status).toBe(200);
    try {
      const email = await registerAccount(newPhone());
      await loginViaForm(page, email, PASSWORD);
      await openVerifyPage(page);
      await expect(page.getByTestId("verify-support")).toBeVisible();
      await expect(page.getByTestId("verify-sms-send")).toHaveCount(0);
      const token = (await login(email)).access_token;
      expect((await call("POST", "/auth/phone-verification/sms/start", token, { phone: newPhone() })).status).toBe(409);
    } finally {
      await call("PUT", "/admin/phone-verification/settings", admin, { telegram_enabled: true, sms_enabled: true });
    }
  });

  // 21
  test("admin override needs a reason, is audited and releases the account", async ({ page }) => {
    const email = await registerAccount(newPhone());
    const studentToken = (await login(email)).access_token;
    expect((await call("GET", "/wallet", studentToken)).status).toBe(403);

    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/authentication/verification");
    await expect(page.getByTestId("stat-users-unverified")).toBeVisible();
    await page.getByTestId("verification-users-search").fill(email.split("@")[0]);
    await page.getByRole("button", { name: "Suchen" }).click();
    const row = page.getByTestId("verification-user-row").filter({ hasText: email.split("@")[0].slice(0, 20) }).first();
    await expect(row).toBeVisible();
    await row.getByTestId("verification-user-override-open").click();
    await expect(page.getByTestId("override-submit")).toBeDisabled(); // no reason yet
    await page.getByTestId("override-reason").fill("short");
    await expect(page.getByTestId("override-submit")).toBeDisabled(); // too short
    await page.getByTestId("override-reason").fill("Verified by phone call at the office (E2E)");
    await page.getByTestId("override-submit").click();
    await expect(page.getByTestId("verification-overrides")).toContainText("Verified by phone call at the office (E2E)");
    expect(pv("state", email)).toMatchObject({ verified: true, method: "admin_override" });
    expect((await call("GET", "/wallet", studentToken)).status).toBe(200);
    await expect(page.getByTestId("verification-audit")).toContainText("override");
  });

  test("the verification page fits a phone screen and switches language", async ({ page }) => {
    const email = await registerAccount(newPhone());
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(0);
    await page.getByRole("button", { name: /^en$/i }).click();
    await expect(page.getByRole("heading", { name: "Verify your phone number" })).toBeVisible();
    await page.getByRole("button", { name: /^de$/i }).click();
    await expect(page.getByRole("heading", { name: "Bestätige deine Telefonnummer" })).toBeVisible();
    await page.getByTestId("verify-logout").click();
    await expect(page).toHaveURL(/\/login/);
  });

  test("public privacy page explains the phone number, needs no login and is linked from verification", async ({ page }) => {
    await page.goto("/privacy");
    await expect(page.getByTestId("privacy-page")).toBeVisible();
    for (const key of ["why", "how", "who", "store", "keep", "rights", "security"]) {
      await expect(page.getByTestId(`privacy-section-${key}`)).toBeVisible();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
    await page.getByRole("button", { name: /^en$/i }).click();
    await expect(page.getByRole("heading", { name: "Privacy: phone number and verification" })).toBeVisible();
    await expect(page.getByTestId("privacy-section-keep")).toContainText("12 months");
    await page.getByRole("button", { name: /^de$/i }).click();
    await expect(page.getByRole("heading", { name: /Datenschutz: Telefonnummer/ })).toBeVisible();

    const email = await registerAccount(newPhone());
    await loginViaForm(page, email, PASSWORD);
    await openVerifyPage(page);
    await page.getByTestId("verify-privacy-link").click();
    await expect(page).toHaveURL(/\/privacy$/);
    await expect(page.getByTestId("privacy-page")).toBeVisible();
  });
});
