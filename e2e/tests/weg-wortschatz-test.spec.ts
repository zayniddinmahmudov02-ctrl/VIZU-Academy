import { expect, test, type Page } from "@playwright/test";

import { PASSWORD, createStudent, loginViaForm, openMapLevel, pickMapLesson } from "./helpers";

// Wortschatz-Test sheet of every book lesson + the questions added to A1 sections without a task of their own (owner 2026-12-26).
// Local stack only; needs the sets in the database (`python -m app.scripts.book_wortschatz_tests apply`).

const SHOTS = process.env.E2E_SHOTS;

async function openA1Lesson1(page: Page) {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/kurse");
  await openMapLevel(page, "A1");
  await (await pickMapLesson(page, 1)).click();
  await expect(page.getByTestId("weg-sheet")).toBeVisible();
}

const tab = (page: Page, sheet: string) => page.locator(`[data-testid="weg-tab"][data-sheet="${sheet}"]`);
const overflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test.describe("Wortschatz-Test and the added A1 questions", () => {
  test("the Wortschatz-Test sheet is on the level colour; a set is checked by the server and counted", async ({ page }, info) => {
    await openA1Lesson1(page);
    await tab(page, "wtest").click();
    const box = page.getByTestId("weg-wtest");
    await expect(box).toBeVisible();
    expect(await box.evaluate((e) => getComputedStyle(e).backgroundImage)).toContain("rgb(21, 101, 216)"); // A1 blue
    const chips = page.getByTestId("weg-wtest-set");
    await expect(chips).toHaveCount(7);
    for (let i = 0; i < 7; i++) {
      await chips.nth(i).click();
      await expect(page.locator('[data-testid="exercise-set"]:visible [data-testid="test-question"]').first()).toBeVisible();
      expect(await overflow(page), `set ${i} overflows sideways`).toBeLessThanOrEqual(1);
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/wtest-${info.project.name}-${i}.png`, fullPage: true });
    }
    await chips.nth(0).click();
    const set = page.locator('[data-testid="exercise-set"]:visible');
    const questions = set.getByTestId("test-question");
    for (let i = 0; i < (await questions.count()); i++) await questions.nth(i).getByTestId("test-option").first().click();
    await set.getByTestId("test-check").click();
    await expect(set.getByTestId("test-result")).toBeVisible();
    await expect(page.getByTestId("weg-wtest-progress")).toContainText("1");
    await expect(chips.nth(0)).toContainText("%");
  });

  test("A1 lesson 1: Lesen has its questions, is handed in and graded; Grammatik and Hören have theirs", async ({ page }, info) => {
    await openA1Lesson1(page);
    await tab(page, "lesen").click();
    const quiz = page.getByTestId("b1-quiz");
    await expect(quiz.getByTestId("b1-quiz-item")).toHaveCount(8);
    // the questions are under the book pages: the button at the top says how many there are and jumps to them
    await expect(page.getByTestId("b1-to-tasks")).toContainText("(8)");
    await page.getByTestId("b1-to-tasks").click();
    await expect(quiz.getByTestId("b1-quiz-item").first()).toBeInViewport();
    const pick = (cell: string, value: string) => quiz.locator(`button[data-cell="${cell}"][data-value="${value}"]`).click();
    for (const [cell, value] of [["xl1", "R"], ["xl2", "F"], ["xl3", "R"], ["xl4", "F"], ["xl5", "R"], ["xl6", "b"], ["xl7", "b"]] as const) await pick(cell, value); // xl7 is wrong on purpose
    await quiz.locator('input[data-cell="xl8"]').fill("9");
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/quiz-${info.project.name}-before.png`, fullPage: true });
    await page.locator('[data-testid="b1-submit-bar"][data-section="lesen"]').getByTestId("b1-section-submit").click();
    await expect(page.getByTestId("b1-closed-score")).toContainText("7");
    await expect(quiz.locator('[data-cell="xl1"][data-result="correct"]')).toBeVisible();
    await expect(quiz.locator('[data-cell="xl7"][data-result="wrong"]')).toBeVisible();
    await expect(quiz.locator('button[data-cell="xl1"][data-value="F"]')).toBeDisabled();
    expect(await overflow(page)).toBeLessThanOrEqual(1);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/quiz-${info.project.name}-after.png`, fullPage: true });

    await tab(page, "grammatik").click();
    await expect(page.getByTestId("b1-quiz").getByTestId("b1-quiz-item")).toHaveCount(11);
    const gap = page.locator('input[data-cell="xg11"]');
    await gap.click();
    await page.locator('[data-testid="b1-chars"] [data-char="ß"]').click();
    await expect(gap).toHaveValue("ß");
    await tab(page, "hoeren").click();
    await expect(page.getByTestId("b1-quiz").getByTestId("b1-quiz-item")).toHaveCount(8);
  });
});
