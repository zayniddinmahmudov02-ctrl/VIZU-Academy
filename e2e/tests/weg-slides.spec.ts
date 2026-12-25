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
      const slide = page.locator(".weg-slide");
      await expect(slide).toHaveAttribute("data-sheet", s);
      expect(Number(await slide.evaluate((e) => getComputedStyle(e).zoom))).toBeGreaterThan(1); // text is one step bigger than in the lesson player
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), `${s} overflows sideways`).toBeLessThanOrEqual(1);
      if (NO_PICTURE.includes(s)) await expect(page.locator('[data-testid="weg-sheet"] img:visible'), `${s} shows a picture`).toHaveCount(0);
      // the section title card of the lesson player is not repeated inside the sheet (the sheet header carries it)
      await expect(page.locator('[data-testid="weg-sheet"] .lms-paper h2').filter({ hasText: /^(Lesen|Hören|Schreiben|Sprechen|Grammatik|Wortschatz)$/ })).toHaveCount(0);
    }
  });
});
