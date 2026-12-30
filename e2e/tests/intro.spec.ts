import { expect, test, type Page } from "@playwright/test";

import { createStudent, loginViaForm, openMapLevel, PASSWORD } from "./helpers";

/** The opening screen of "/" (features/intro): guests only, once in 24 hours, skippable, every button leads to an existing
 * page. Local stack only. */

const KEY = "vizu_intro_seen_at";
const C1_LINE = "Zoʻr! Unda C1 sari";
const A1_LINE = "Hech gap emas!";

function watchErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
  return errors;
}

const intro = (page: Page) => page.getByTestId("intro");
const question = (page: Page) => page.locator("#intro-bubble");
const answerReady = (page: Page) => expect(page.locator("#intro-yes")).toBeVisible({ timeout: 10_000 });

test("guest: the penguin hops in and asks; the page behind is locked; skip closes for 24 hours", async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto("/");
  await expect(intro(page)).toBeVisible();
  await expect(question(page)).toBeHidden(); // still hopping
  await answerReady(page);
  await expect(question(page)).toContainText("Menda B2 sertifikati bor!");
  await expect(page.locator("#intro-jumper")).toHaveClass(/intro-wave/);
  await expect(intro(page)).not.toContainText("Namuna");
  await expect(intro(page).locator("nav")).toHaveCount(0);
  await expect(intro(page).getByAltText("VIZU Academy logosi")).toHaveAttribute("src", /\/branding\/vizu-logo-128\.png/);
  await expect(page.locator("#intro-sound")).toHaveCount(0); // no pingvin.mp3 in the project
  await expect(page.locator("body > main")).toHaveAttribute("inert", "");
  expect(await page.evaluate(() => getComputedStyle(document.body).overflow)).toBe("hidden");
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => !!document.activeElement?.closest("[data-testid=intro]")), `Tab ${i}`).toBe(true);
  }
  for (let i = 0; i < 4; i++) {
    await page.keyboard.press("Shift+Tab");
    expect(await page.evaluate(() => !!document.activeElement?.closest("[data-testid=intro]")), `Shift+Tab ${i}`).toBe(true);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);

  await page.locator("#intro-again").click();
  await expect(question(page)).toBeHidden();
  await answerReady(page);

  await page.locator("#intro-skip").click();
  await expect(intro(page)).toBeHidden();
  await expect(page.locator("body > main")).not.toHaveAttribute("inert", "");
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

test("Escape closes; a later visit inside the same day shows nothing", async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto("/");
  await answerReady(page);
  await page.keyboard.press("Escape");
  await expect(intro(page)).toBeHidden();
  await page.goto("/");
  await expect(intro(page)).toBeHidden();
  expect(errors).toEqual([]);
});

for (const [name, button, line, url] of [
  ["Menda ham bor -> C1", "#intro-yes", C1_LINE, "/login?next=%2Fkurse%3Flevel%3DC1"],
  ["Hali yo'q -> A1", "#intro-no", A1_LINE, "/login?next=%2Fkurse%3Flevel%3DA1"],
  ["0 dan boshlash -> A1", "#intro-start", "", "/login?next=%2Fkurse%3Flevel%3DA1"],
  ["Darajamni aniqlash -> level test", "#intro-test", "", "/login?next=%2Fvizu-multilevel"],
] as const) {
  test(name, async ({ page }) => {
    const errors = watchErrors(page);
    await page.goto("/");
    await answerReady(page);
    const clicked = Date.now();
    await page.locator(button).click();
    if (line) await expect(question(page)).toContainText(line);
    await page.waitForURL((u) => u.pathname === "/login");
    if (line) expect(Date.now() - clicked, "waits 1.5 s on the answer").toBeGreaterThanOrEqual(1500);
    expect(new URL(page.url()).pathname + new URL(page.url()).search).toBe(url);
    await expect(intro(page)).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.className)).not.toContain("intro-");
    expect(errors).toEqual([]);
  });
}

test("reduced motion: the finished picture at once", async ({ page }) => {
  const errors = watchErrors(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator("#intro-yes")).toBeVisible({ timeout: 2000 });
  await expect(page.locator("#intro-mover")).toBeVisible();
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
  expect(errors).toEqual([]);
});

test("Android app: the back button closes the intro", async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    const app = { addListener: (_: string, cb: unknown) => { w.__back = cb; return { remove: () => undefined }; }, getInfo: async () => ({ version: "99.0.0", build: "999" }) };
    w.Capacitor = { isNativePlatform: () => true, getPlatform: () => "android", Plugins: { App: app } };
  });
  await page.goto("/");
  await answerReady(page);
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

test("signed in (browser or Android app): no intro; the level link opens that level on the map", async ({ page, browser }) => {
  const app = await browser.newContext();
  const appPage = await app.newPage();
  await appPage.addInitScript(() => { (window as unknown as Record<string, unknown>).__VIZU_SESSION__ = { access: "x", refresh: "y" }; });
  await appPage.goto("/", { waitUntil: "commit" });
  await expect(appPage.getByTestId("intro")).toHaveCount(1);
  await expect(appPage.getByTestId("intro")).toBeHidden();
  await app.close();

  const errors = watchErrors(page);
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/");
  await expect(page).toHaveURL(/\/dashboard/);
  expect(await page.evaluate((key) => localStorage.getItem(key), KEY)).toBeNull();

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
