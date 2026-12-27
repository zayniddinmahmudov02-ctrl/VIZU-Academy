import { expect, test, type Page } from "@playwright/test";

import { PASSWORD, apiToken, createStudent, loginViaForm, useLanguage } from "./helpers";

/** Daily study reminders. Needs VAPID keys on the local backend (python -m app.scripts.reminders_vapid --apply, or env).
 * The browser's push service is replaced by a stub here (test browsers cannot reach it); everything else is real. */

const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8000";

async function stubPush(page: Page) {
  await page.addInitScript(() => {
    const keys = {
      p256dh: "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4",
      auth: "BTBZMqHH6r4Tts7J_aSIgg",
    };
    const make = () => ({
      endpoint: `https://fcm.googleapis.com/fcm/send/e2e-${localStorage.getItem("e2e-push-id")}`,
      options: { applicationServerKey: null },
      toJSON() { return { endpoint: this.endpoint, keys }; },
      async unsubscribe() { localStorage.removeItem("e2e-push-on"); return true; },
    });
    if (!localStorage.getItem("e2e-push-id")) localStorage.setItem("e2e-push-id", String(Math.random()).slice(2));
    PushManager.prototype.subscribe = async function () {
      localStorage.setItem("e2e-push-on", "1");
      return make() as unknown as PushSubscription;
    };
    PushManager.prototype.getSubscription = async function () {
      return localStorage.getItem("e2e-push-on") ? (make() as unknown as PushSubscription) : null;
    };
  });
}

async function student(page: Page) {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/dashboard/);
  return email;
}

async function state(email: string) {
  const token = await apiToken(email, PASSWORD);
  return (await fetch(`${API}/api/v1/reminders`, { headers: { Authorization: `Bearer ${token}` } })).json();
}

test.describe("study reminders", () => {
  test.beforeEach(async ({ page, context }) => {
    await useLanguage(page, "uz");
    await stubPush(page);
    await context.grantPermissions([]);
    // headless Chrome answers "denied" by itself: the tests decide what the browser says
    await page.addInitScript(() => {
      const answer = () => (localStorage.getItem("e2e-permission") ?? "default") as NotificationPermission;
      Object.defineProperty(Notification, "permission", { get: answer, configurable: true });
      Notification.requestPermission = async () => {
        localStorage.setItem("e2e-asked", "1");
        const result = localStorage.getItem("e2e-answer") ?? "granted";
        localStorage.setItem("e2e-permission", result);
        return result as NotificationPermission;
      };
    });
  });

  test("Keyinroq comes back after three days; Yoqish asks the browser and subscribes", async ({ page }) => {
    const email = await student(page);
    const prompt = page.getByTestId("reminder-prompt");
    await expect(prompt).toBeVisible();
    await expect(prompt).toContainText("Dars eslatmalarini yoqasizmi?");
    expect(await page.evaluate(() => localStorage.getItem("e2e-asked"))).toBeNull(); // the browser is not asked yet
    await page.getByTestId("reminder-later").click();
    await expect(prompt).toBeHidden();
    await page.reload();
    await page.waitForTimeout(3000);
    await expect(prompt).toBeHidden();

    await page.evaluate(() => {
      for (const key of Object.keys(localStorage)) {
        if (key.startsWith("vizu.reminders.later.")) localStorage.setItem(key, String(Date.now() - 4 * 86_400_000));
      }
    });
    await page.reload();
    await expect(prompt).toBeVisible();
    await page.getByTestId("reminder-enable").click();
    await expect(page.getByTestId("reminder-prompt-done")).toBeVisible();
    expect(await page.evaluate(() => localStorage.getItem("e2e-asked"))).toBe("1");
    const saved = await state(email);
    expect(saved.settings.enabled).toBe(true);
    expect(saved.devices).toBe(1);
    await page.getByTestId("reminder-later").click();
    await page.reload();
    await page.waitForTimeout(3000);
    await expect(prompt).toBeHidden();
  });

  test("a refused permission is explained and not asked again", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("e2e-answer", "denied"));
    await student(page);
    await page.getByTestId("reminder-enable").click();
    await expect(page.getByTestId("reminder-help-denied")).toBeVisible();
    await page.getByTestId("reminder-later").click();
    await page.goto("/settings#eslatmalar");
    await expect(page.getByTestId("reminder-help-denied")).toBeVisible();
    await expect(page.getByTestId("reminder-device-enable")).toHaveCount(0);
  });

  test("settings: switches, times, test message", async ({ page }) => {
    test.setTimeout(120_000); // the test message really goes to the push service: on a slow network that takes a while
    const email = await student(page);
    await page.getByTestId("reminder-later").click();
    await page.goto("/settings#eslatmalar");
    const card = page.getByTestId("reminder-settings");
    await expect(card).toBeVisible();
    await expect(page.getByTestId("reminder-test")).toBeDisabled();
    await page.getByTestId("reminder-device-enable").click();
    await expect(page.getByTestId("reminder-device-on")).toBeVisible();

    await page.getByTestId("reminder-toggle-kurs").click();
    await expect(page.getByTestId("reminder-toggle-kurs")).toHaveAttribute("aria-checked", "false");
    await page.getByTestId("reminder-time-media_1").fill("20:30");
    await page.getByTestId("reminder-time-media_1").press("Enter");
    await expect.poll(async () => (await state(email)).settings.slots[4].time).toBe("20:30");
    expect((await state(email)).settings.kinds.kurs).toBe(false);

    await page.reload();
    await expect(page.getByTestId("reminder-toggle-kurs")).toHaveAttribute("aria-checked", "false");
    await expect(page.getByTestId("reminder-time-media_1")).toHaveValue("20:30");

    await page.getByTestId("reminder-test").click();
    await expect(page.getByTestId("reminder-note")).not.toBeEmpty({ timeout: 70_000 }); // the stub endpoint is unknown to Google: sent or refused, both are told

    await page.getByTestId("reminder-master").click();
    await expect.poll(async () => (await state(email)).settings.enabled).toBe(false);
    const width = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
    expect(width[0]).toBeLessThanOrEqual(width[1]);
    await page.goto("/dashboard");
    await page.waitForTimeout(3000);
    await expect(page.getByTestId("reminder-prompt")).toBeHidden(); // switched off on purpose: no new offer
  });

  test("logging out takes this browser's subscription with it", async ({ page, isMobile }) => {
    const email = await student(page);
    await page.getByTestId("reminder-enable").click();
    await expect(page.getByTestId("reminder-prompt-done")).toBeVisible();
    await page.getByTestId("reminder-later").click();
    expect((await state(email)).devices).toBe(1);
    if (isMobile) {
      await page.getByRole("button", { name: /Men/ }).first().click();
      await page.getByTestId("mobile-logout").click();
    } else {
      await page.getByRole("button", { name: /E2E/i }).first().click();
      await page.getByRole("menuitem").last().click();
    }
    await expect(page).toHaveURL(/\/login/);
    await expect.poll(async () => (await state(email)).devices).toBe(0);
  });

  test("a tapped reminder lands on the right page", async ({ page }) => {
    await student(page);
    await page.goto("/erinnerung/wortschatz");
    await expect(page).toHaveURL(/\/woerterbuch\?tab=random/);
    await expect(page.getByTestId("wb-tab-random")).toHaveAttribute("aria-selected", "true");
    await page.goto("/erinnerung/media");
    await expect(page).toHaveURL(/\/medien$/);
    await page.goto("/erinnerung/kurs");
    await expect(page).toHaveURL(/\/kurse$/); // a new student has no lesson yet
  });

  test("a signed-out tap goes through the login and then on", async ({ page }) => {
    const email = await createStudent();
    await page.goto("/erinnerung/media");
    await expect(page).toHaveURL(/\/login\?next=/);
    await page.locator('input[name="identifier"], input[type="text"], input[type="email"]').first().fill(email);
    await page.locator('input[type="password"]').fill(PASSWORD);
    await page.locator('button[type="submit"]').click();
    await expect(page).toHaveURL(/\/medien$/);
  });
});
