import { expect, test } from "@playwright/test";

import { PASSWORD, createStudent, loginViaForm, useLanguage } from "./helpers";
import { adminToken, call } from "./support/phone-verification";

/**
 * Optional phone verification (2026-12-12) — local stack only. Same backend as phone-verification-mandatory.spec.ts (fake Telegram bot
 * token, SMS_PROVIDER=mock) but with PHONE_VERIFICATION_REQUIRED=false: nobody is blocked, /verify-phone has a skip button and the
 * Settings page has an entry that starts the verification any time.
 */
test.describe("optional phone verification", () => {
  test.beforeAll(async () => {
    const token = await adminToken();
    const res = await call("PUT", "/admin/phone-verification/settings", token, {
      telegram_enabled: true,
      sms_enabled: false,
      default_channel: "telegram",
      resend_cooldown_seconds: 30,
      max_starts_per_ip_per_hour: 50,
      max_starts_per_user_per_hour: 20,
      max_sms_per_phone_per_hour: 5,
    });
    expect(res.status, JSON.stringify(res.json)).toBe(200);
  });

  test.beforeEach(async ({ page }) => {
    await useLanguage(page, "uz");
  });

  test("an unverified student is not blocked, skips the page and starts the verification from Settings", async ({ page }) => {
    const email = await createStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/); // no redirect to /verify-phone

    await page.goto("/settings");
    await expect(page.getByTestId("settings-phone-verification")).toBeVisible();
    await page.getByTestId("settings-verify-phone").click();
    await expect(page).toHaveURL(/\/verify-phone/);
    await expect(page.getByTestId("verify-required-notice")).toHaveCount(0);

    await page.getByTestId("verify-skip").click();
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/kurse");
    await expect(page).toHaveURL(/\/kurse/); // other areas stay open
  });
});
