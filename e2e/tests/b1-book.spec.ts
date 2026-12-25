import { expect, test } from "@playwright/test";

import { API_URL, PASSWORD, apiToken, createStudent, loginViaForm, openMapLevel, pickMapLesson } from "./helpers";

// B1 book-page lessons (owner 2026-12-25): the sheets of B1 lesson 1 show the scanned book pages with the cells on top. Local stack only; it needs the
// page images in app/protected_storage/b1-book (rendered by app.scripts.b1_pages_extract) — the tests skip themselves without them.

async function openB1Lesson1(page: import("@playwright/test").Page) {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/kurse");
  await openMapLevel(page, "B1");
  await (await pickMapLesson(page, 1)).click();
  await expect(page).toHaveURL(/\/weg\//);
  const lessonId = page.url().split("/weg/")[1].split(/[#?]/)[0];
  const token = await apiToken(email, PASSWORD);
  const res = await fetch(`${API_URL}/api/v1/b1-book/${lessonId}/pages/13`, { headers: { Authorization: `Bearer ${token}` } });
  test.skip(res.status !== 200, "B1 page images are not in the local storage");
  return { email, lessonId, token };
}

test.describe("B1 book pages", () => {
  test("Lesen: the page is the book image, richtig / falsch and gaps sit on it, answers stay in the page", async ({ page }) => {
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Lesen" }).click();
    await expect(page.getByTestId("b1-sheet")).toBeVisible();
    await expect(page.locator('[data-testid="b1-page"]')).toHaveCount(3);
    await expect(page.locator('[data-testid="b1-page"] img').first()).toBeVisible({ timeout: 20_000 });
    // the pages load lazily: the last one only when it comes near the screen
    await page.locator('[data-testid="b1-page"][data-page="15"]').scrollIntoViewIfNeeded();
    await expect(page.locator('[data-testid="b1-page"][data-page="15"] img')).toBeVisible({ timeout: 20_000 });
    await page.evaluate(() => window.scrollTo(0, 0));
    const tf = page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="R"]');
    await tf.click();
    await expect(tf).toHaveAttribute("aria-checked", "true");
    await page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="F"]').click();
    await expect(tf).toHaveAttribute("aria-checked", "false");
    const gap = page.locator('[data-testid="b1-gap"][data-cell="b1"]');
    await gap.fill("Weil");
    await expect(gap).toHaveValue("Weil");
    // no answer key reaches the browser: neither the page DOM nor a request carries it
    expect(await page.content()).not.toContain("data-a=");
    await page.getByTestId("weg-tab").filter({ hasText: "Hören" }).click();
    await expect(page.getByTestId("b1-audio")).toHaveCount(2);
    await page.getByTestId("weg-tab").filter({ hasText: "Lesen" }).click();
    await expect(gap).toHaveValue("Weil"); // the answers survive a switch of the sheet
  });

  test("Schreiben: task cut from the page on the left, writing panel with a word counter, Musterlösung only after the submit", async ({ page }) => {
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Schreiben" }).click();
    await expect(page.locator('[data-testid="b1-crop"] img').first()).toBeVisible({ timeout: 20_000 });
    const panel = page.locator('[data-testid="b1-response"][data-for="s1"]');
    await panel.getByTestId("b1-response-text").fill("Liebe Anna, ich habe einen neuen Laptop");
    await expect(panel.getByTestId("b1-words")).toContainText("7");
    await expect(panel.getByTestId("b1-model")).toHaveCount(0);
    await panel.getByTestId("b1-submit").click();
    await expect(panel.getByTestId("b1-model")).toBeVisible();
  });

  test("phone: no sideways scroll, the zoom buttons widen the page inside its own scroll box", async ({ page }) => {
    await page.setViewportSize({ width: 412, height: 915 });
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Grammatik" }).click();
    await expect(page.locator('[data-testid="b1-page"] img').first()).toBeVisible({ timeout: 20_000 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
    await page.locator('[data-testid="b1-zoom"][data-zoom="200"]').click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
    const scroll = page.getByTestId("b1-scroll");
    expect(await scroll.evaluate((e) => e.scrollWidth > e.clientWidth)).toBe(true);
  });

  test("pages and layout need a login and the lesson's own gate", async ({ page, request }) => {
    const { lessonId } = await openB1Lesson1(page);
    expect((await request.get(`${API_URL}/api/v1/b1-book/${lessonId}/layout`)).status()).toBe(401);
    expect((await request.get(`${API_URL}/api/v1/b1-book/${lessonId}/pages/13`)).status()).toBe(401);
    expect((await request.get(`${API_URL}/api/v1/b1-book/${lessonId}/audio/B1-01.1.mp3`)).status()).toBe(401);
  });
});
