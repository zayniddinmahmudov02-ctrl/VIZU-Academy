import { expect, test } from "@playwright/test";

import { PASSWORD, createStudent, loginViaForm, openMapLevel, pickMapLesson } from "./helpers";

// Mein Weg lesson sheets look like slides of the book (owner 2026-12-24): bigger text, no pictures on Wortschatz / Grammatik / Natijalar,
// no title card of its own inside a sheet, no sideways scrolling. Local stack only (free first A2 lesson of a new student).

const NO_PICTURE = ["wortschatz", "grammatik", "natijalar"];

test.describe("Mein Weg sheets", () => {
  test("one click on a lesson dot of the map opens that lesson; a closed lesson opens with its purchase sheet", async ({ page }) => {
    const email = await createStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/kurse");
    await page.getByTestId("weg-map").waitFor();
    const dot = (level: string, n: number) => page.locator(`[data-testid="weg-dot"][data-level="${level}"][data-number="${n}"]`);

    // A2 is not open in the panel and the student has no progress there: the cards are loaded on the click
    await dot("A2", 1).dispatchEvent("click");
    await expect(page).toHaveURL(/\/weg\//);
    await expect(page.getByTestId("weg-sheet")).toBeVisible();
    await expect(page.getByTestId("lms-lesson-lock")).toHaveCount(0);

    await page.goto("/kurse");
    await page.getByTestId("weg-map").waitFor();
    await dot("A2", 2).dispatchEvent("click"); // no purchase: lesson 2 is closed
    await expect(page).toHaveURL(/\/weg\//);
    await expect(page.getByTestId("lms-purchase-modal")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  });

  test("level panel: a Wiederholung after every third lesson and the closing test, on all five levels; a test opens its sheet", async ({ page }) => {
    const email = await createStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/kurse");
    const units = page.getByTestId("weg-unit");
    for (const [level, count] of [["A1", 5], ["A2", 5], ["B2", 11], ["C1", 8], ["B1", 7]] as const) {
      await openMapLevel(page, level);
      await expect(units).toHaveCount(count);
      await expect(page.locator('[data-testid="weg-unit"][data-unit="Y"]')).toHaveCount(1);
      if (level === "B2" || level === "C1") {
        await units.first().click();
        await expect(page.getByTestId("weg-preview-soon")).toBeVisible();
        await expect(page.getByTestId("weg-open-unit")).toHaveCount(0);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
      if (level !== "B1") await page.getByTestId("weg-panel-close").click(); // B1 stays open: all its lessons are published locally
    }
    // the order in the list: three lessons, then their Wiederholung
    const order = await page.getByTestId("weg-nodes").locator("button").evaluateAll((els) => els.slice(0, 5).map((e) => e.getAttribute("data-unit") ?? e.getAttribute("data-number")));
    expect(order).toEqual(["1", "2", "3", "W1", "4"]);

    await page.locator('[data-testid="weg-unit"][data-unit="W1"]').click();
    await expect(page.getByTestId("weg-preview-title")).toHaveText("Wiederholung 1");
    await page.getByTestId("weg-open-unit").click(); // lesson 3 is closed without a purchase
    await expect(page).toHaveURL(/\/weg\/.+\?sheet=wiederholung/);
    await expect(page.getByTestId("lms-purchase-modal")).toBeVisible();
  });

  test("map: Wiederholung / Abschluss stars on the A1, A2 and B1 stretches (not lessons), a click opens the lesson's Wiederholung tab, the setting hides them", async ({ page }) => {
    const email = await createStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/kurse");
    await page.getByTestId("weg-map").waitFor();
    const stars = page.getByTestId("weg-star");
    await expect(stars).toHaveCount(17); // A1 / A2: W1-W4 + the closing test; B1: W1-W6 + the closing test
    for (const [level, count] of [["A1", 5], ["A2", 5], ["B1", 7]] as const) await expect(page.locator(`[data-testid="weg-star"][data-level="${level}"]`)).toHaveCount(count);
    await expect(page.locator('[data-testid="weg-star"][data-kind="final"]')).toHaveCount(3);
    await expect(page.locator('[data-testid="weg-dot"][data-level="B1"]')).toHaveCount(20); // the stars are not lesson dots
    await page.locator('[data-testid="weg-star"][data-level="B1"]').nth(1).dispatchEvent("click"); // W2 follows lesson 6 (closed without a purchase: the lesson opens with its purchase sheet)
    await expect(page).toHaveURL(/\/weg\/.+\?sheet=wiederholung/);
    await expect(page.getByTestId("lms-purchase-modal")).toBeVisible();

    await page.goto("/settings");
    const sw = page.getByTestId("settings-weg-stars-switch");
    await expect(sw).toHaveAttribute("aria-checked", "true");
    await sw.click();
    await expect(sw).toHaveAttribute("aria-checked", "false");
    await page.goto("/kurse");
    await page.getByTestId("weg-map").waitFor();
    await expect(page.locator('[data-testid="weg-dot"]').first()).toBeVisible();
    await expect(page.getByTestId("weg-star")).toHaveCount(0);
  });

  test("slide look: big text, no pictures on Wortschatz / Grammatik / Natijalar, no horizontal scroll", async ({ page }) => {
    const email = await createStudent();
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/kurse");
    await openMapLevel(page, "A2");
    await (await pickMapLesson(page, 1)).click();
    await expect(page).toHaveURL(/\/weg\//);
    await expect(page.getByTestId("weg-sheet")).toBeVisible();

    const sheets = await page.getByTestId("weg-tab").evaluateAll((els) => els.map((e) => e.getAttribute("data-sheet")!));
    expect(sheets).toEqual(expect.arrayContaining(["wortschatz", "grammatik", "natijalar"]));
    for (const s of sheets) {
      await page.locator(`[data-testid="weg-tab"][data-sheet="${s}"]`).click();
      await expect(page.getByTestId("weg-sheet")).toHaveAttribute("data-sheet", s);
      // a section that has a book page (A1 / A2 / B1) shows that page as it is; the others are the enlarged "slide" sheets
      const slide = page.locator('[data-testid="weg-sheet"] .lms-paper > div[data-sheet]');
      await expect(slide).toHaveAttribute("data-sheet", s);
      const bookPage = (await slide.getAttribute("data-b1")) === "1";
      if (!bookPage) expect(Number(await slide.evaluate((e) => getComputedStyle(e).zoom))).toBeGreaterThan(1); // text is one step bigger than in the lesson player
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), `${s} overflows sideways`).toBeLessThanOrEqual(1);
      if (!bookPage && NO_PICTURE.includes(s)) await expect(page.locator('[data-testid="weg-sheet"] img:visible'), `${s} shows a picture`).toHaveCount(0);
      // the section title card of the lesson player is not repeated inside the sheet (the sheet header carries it)
      await expect(page.locator('[data-testid="weg-sheet"] .lms-paper h2').filter({ hasText: /^(Lesen|Hören|Schreiben|Sprechen|Grammatik|Wortschatz)$/ })).toHaveCount(0);
    }
  });
});
