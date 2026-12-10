import { expect, test } from "@playwright/test";

import { ADMIN, loginViaForm } from "./helpers";
import { adminToken, call } from "./support/phone-verification";

/**
 * Play Mobile in /admin/authentication/verification — local stack only (never production, never a real SMS).
 *
 * Backend: uvicorn on :8000 (one worker, DATABASE_NAME=vizu_gcr_e2e) with
 *   PHONE_VERIFICATION_REQUIRED=false  SMS_PROVIDER=playmobile  PLAYMOBILE_API_LOGIN=e2e-login  PLAYMOBILE_API_PASSWORD=e2e-pw-NEVER-SHOWN
 *   PLAYMOBILE_ORIGINATOR=VIZU  PLAYMOBILE_CALLBACK_SECRET=e2e-callback-secret  HTTPS_PROXY=http://127.0.0.1:9  (nothing can leave the machine)
 * The readiness check must send nothing and must never show the password.
 */
const FAKE_PASSWORD = "e2e-pw-NEVER-SHOWN";

test.describe("Play Mobile readiness in the admin panel", () => {
  test("provider, readiness without a request, delivery capability, no secret on the page", async ({ page }) => {
    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/authentication/verification");

    await expect(page.getByTestId("verification-sms-provider")).toHaveText("Play Mobile");
    await expect(page.getByTestId("verification-provider")).toContainText("konfiguriert");
    await expect(page.getByTestId("verification-delivery-capability")).toContainText("Callback");
    await expect(page.getByTestId("verification-delivery-refresh")).toBeDisabled(); // Play Mobile has no status query: reports are pushed

    await page.getByTestId("verification-health-check").click();
    const readiness = page.getByTestId("verification-sms-readiness");
    await expect(readiness).toBeVisible();
    await expect(readiness).toContainText("Zugangsdaten gesetzt");
    await expect(readiness).toContainText("Absender (Originator) gesetzt");
    await expect(readiness).toContainText("Nur die Konfiguration wurde geprüft");
    await expect(page.getByTestId("verification-health")).toContainText("bereit");
    await expect(page.getByTestId("verification-sms-activity")).toContainText("Letzte akzeptierte SMS");

    const html = await page.content();
    expect(html).not.toContain(FAKE_PASSWORD);
    expect(html).not.toContain("e2e-login");
    expect(html).not.toContain("e2e-callback-secret");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  });

  test("the API answers with the readiness only, never a credential, and the callback is closed without the secret", async () => {
    const token = await adminToken();
    const health = await call("GET", "/admin/phone-verification/health", token);
    expect(health.status).toBe(200);
    expect(health.json?.sms).toMatchObject({ provider: "playmobile", configured: true, ok: true, credentials_checked: false, delivery_reports: "callback" });
    const raw = JSON.stringify(health.json);
    for (const secret of [FAKE_PASSWORD, "e2e-login", "e2e-callback-secret"]) expect(raw).not.toContain(secret);
    const overview = await call("GET", "/admin/phone-verification/overview", token);
    expect(JSON.stringify(overview.json)).not.toContain(FAKE_PASSWORD);

    const wrong = await call("POST", "/sms/playmobile/wrong-secret/status", null, { messages: [] });
    expect(wrong.status).toBe(404);
    const right = await call("POST", "/sms/playmobile/e2e-callback-secret/status", null, { messages: [{ "message-id": "vz" + "0".repeat(32), status: "Delivered" }] });
    expect(right.status).toBe(200);
    expect(right.json).toMatchObject({ ok: true, applied: 0 }); // unknown id: nothing to apply
  });
});
