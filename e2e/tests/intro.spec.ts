import { expect, test, type Page } from "@playwright/test";

import { ADMIN, apiToken, createStudent, loginViaForm, openMapLevel, PASSWORD } from "./helpers";

/** The opening screen of "/" (features/intro), once in 24 hours: the penguin, its line and one button. "Saytni ochish" =
 * one hop, the screen goes away; a device with a session lands in the student panel (admin too), a guest on the welcome
 * page. Local stack only. */

const KEY = "vizu_intro_seen_at";
const LINE = "Men nemis tilini VIZU bilan oʻrganyapman.";

function watchErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
  return errors;
}

const intro = (page: Page) => page.getByTestId("intro");
const line = (page: Page) => page.locator("#intro-bubble");
const button = (page: Page) => page.getByTestId("intro-open");
const arrived = (page: Page) => expect(line(page)).toBeVisible({ timeout: 10_000 });

/** Records how high the penguin gets (px above the ground), from now on. */
async function watchHop(page: Page) {
  await page.evaluate(() => {
    const w = window as unknown as { __hop: number[] };
    w.__hop = [];
    const look = () => {
      const el = document.getElementById("intro-jumper");
      if (!el) return;
      w.__hop.push(-new DOMMatrix(getComputedStyle(el).transform).m42);
      requestAnimationFrame(look);
    };
    look();
  });
}
/** Number of times the penguin left the ground. */
const hops = (page: Page) => page.evaluate(() => {
  const seen = (window as unknown as { __hop: number[] }).__hop;
  return seen.filter((y, i) => y > 40 && (seen[i - 1] ?? 0) <= 40).length;
});

test("guest: only the penguin, its line and one button; it opens the welcome page for 24 hours", async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto("/");
  await expect(intro(page)).toBeVisible();
  await expect(button(page)).toBeVisible(); // at once, without waiting for the penguin
  await expect(line(page)).toBeHidden(); // still hopping in
  await arrived(page);
  await expect(line(page)).toContainText(LINE);
  await expect(line(page)).toContainText("Sen ham oʻrgan!");
  await expect(page.locator("#intro-jumper")).toHaveClass(/intro-wave/);
  // nothing else to read or press
  await expect(intro(page).locator("button, a, img, header, h1, audio")).toHaveCount(1);
  expect((await intro(page).innerText()).replace(/\s+/g, " ").trim()).toBe(`${LINE} Sen ham oʻrgan! Saytni ochish`);

  await expect(page.locator("body > main")).toHaveAttribute("inert", "");
  expect(await page.evaluate(() => getComputedStyle(document.body).overflow)).toBe("hidden");
  for (const key of ["Tab", "Tab", "Shift+Tab"]) {
    await page.keyboard.press(key);
    await expect(button(page)).toBeFocused();
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);

  await watchHop(page);
  await button(page).click();
  await expect(intro(page)).toBeHidden();
  expect(await hops(page), "one hop on the spot").toBe(1);
  await expect(page).toHaveURL(/\/$/);
  await expect(page.locator("body > main")).not.toHaveAttribute("inert", "");
  expect(await page.evaluate(() => document.documentElement.className)).not.toContain("intro-");
  await page.getByRole("link", { name: /Ich habe bereits ein Konto/ }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goBack();
  await expect(intro(page)).toBeHidden();
  await page.reload();
  await expect(intro(page)).toBeHidden();

  await page.evaluate((key) => localStorage.setItem(key, String(Date.now() - 25 * 3600 * 1000)), KEY);
  await page.reload();
  await expect(intro(page)).toBeVisible();
  expect(errors).toEqual([]);
});

test("pressed while the penguin is still coming: it hurries in, hops, and the site opens; Escape does the same", async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto("/");
  await button(page).click();
  await expect(intro(page)).toBeHidden({ timeout: 4000 });
  await page.evaluate((key) => localStorage.removeItem(key), KEY);
  await page.goto("/");
  await arrived(page);
  await page.keyboard.press("Escape");
  await expect(intro(page)).toBeHidden();
  await page.goto("/");
  await expect(intro(page)).toBeHidden();
  expect(errors).toEqual([]);
});

for (const height of [360, 560]) {
  test(`low window (${height}px): the button and the line are inside the screen`, async ({ page }) => {
    await page.setViewportSize({ width: height === 360 ? 780 : 360, height });
    await page.goto("/");
    await arrived(page);
    for (const part of [button(page), line(page), page.locator("#intro-jumper")]) await expect(part).toBeInViewport({ ratio: 0.99 });
  });
}

test("reduced motion: the finished picture at once", async ({ page }) => {
  const errors = watchErrors(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(line(page)).toBeVisible({ timeout: 2000 });
  await expect(page.locator("#intro-mover")).toBeVisible();
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
  await button(page).click();
  await expect(intro(page)).toBeHidden();
  expect(errors).toEqual([]);
});

test("Android app: the back button closes the intro", async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    const app = { addListener: (_: string, cb: unknown) => { w.__back = cb; return { remove: () => undefined }; }, getInfo: async () => ({ version: "99.0.0", build: "999" }) };
    w.Capacitor = { isNativePlatform: () => true, getPlatform: () => "android", Plugins: { App: app } };
  });
  await page.goto("/");
  await arrived(page);
  await page.waitForFunction(() => "__back" in window);
  await page.evaluate(() => (window as unknown as { __back: (e: { canGoBack: boolean }) => void }).__back({ canGoBack: false }));
  await expect(intro(page)).toBeHidden();
  await expect(page.getByTestId("back-exit-hint")).toHaveCount(0); // the press was used on the intro, not on closing the app
});

test.describe("before the page's scripts arrive", () => {
  test.use({ serviceWorkers: "block" });

  test("the intro is already there, and gives the welcome page back when they never come", async ({ page, isMobile }) => {
    test.setTimeout(60_000);
    await page.route("**/_next/static/**/*.js", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 14_000));
      await route.continue().catch(() => undefined);
    });
    await page.goto("/", { waitUntil: "commit" });
    await expect(intro(page)).toBeVisible();
    if (isMobile) await expect(page.locator("#intro-scene")).toHaveAttribute("viewBox", "638 -300 540 1200");
    await expect(intro(page)).toBeHidden({ timeout: 12_000 });
  });
});

/** Signs the browser in without the form (the tokens the login page would store). */
async function signIn(page: Page, email: string, password: string) {
  const token = await apiToken(email, password);
  await page.addInitScript((t) => localStorage.setItem("vizu_access_token", t), token);
}

test("a device that is signed in: the intro stays until the button is pressed, then the student panel opens, never /login", async ({ page }) => {
  const errors = watchErrors(page);
  const visited: string[] = [];
  page.on("framenavigated", (f) => f === page.mainFrame() && visited.push(new URL(f.url()).pathname));
  await signIn(page, await createStudent(), PASSWORD);
  await page.goto("/");
  await arrived(page);
  await page.waitForTimeout(1000); // the session is known by now: it must not cut the intro off
  await expect(intro(page)).toBeVisible();
  await button(page).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(intro(page)).toHaveCount(0);
  await expect(page.getByRole("heading", { name: /Willkommen zurück/ })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.className)).not.toContain("intro-");
  expect([...new Set(visited)]).toEqual(["/", "/dashboard"]);

  await page.goto("/"); // the same day: straight on
  await expect(page).toHaveURL(/\/dashboard$/);
  expect(visited).not.toContain("/login");
  expect(errors).toEqual([]);
});

test("a signed-in admin gets the student panel too", async ({ page }) => {
  await signIn(page, ADMIN.email, ADMIN.password);
  await page.goto("/");
  await arrived(page);
  await button(page).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.waitForTimeout(1500); // the panel guard does not send the admin on
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto("/");
  await expect(page).toHaveURL(/\/dashboard$/);
  // the admin panel chosen last on this device is kept as before
  await page.evaluate(() => localStorage.setItem("vizu-active-panel", "admin"));
  await page.goto("/");
  await expect(page).toHaveURL(/\/admin/);
});

test("an ended session: the button leads to the sign-in page, nothing hangs", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("vizu_access_token", "x.y.z"));
  await page.goto("/");
  await arrived(page);
  await button(page).click();
  await expect(page).toHaveURL(/\/login\?next=%2Fdashboard$/);
});

test("a level link opens that level on the map", async ({ page }) => {
  const errors = watchErrors(page);
  await loginViaForm(page, await createStudent(), PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/kurse?level=C1");
  await expect(page.getByTestId("weg-level-panel")).toBeVisible();
  await expect(page.getByTestId("weg-level-panel")).toContainText("C1");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("weg-level-panel")).toHaveCount(0);
  await openMapLevel(page, "A1"); // the map itself works as before
  await page.goto("/kurse");
  await expect(page.getByTestId("weg-map")).toBeVisible();
  await expect(page.getByTestId("weg-level-panel")).toHaveCount(0);
  expect(errors).toEqual([]);
});
