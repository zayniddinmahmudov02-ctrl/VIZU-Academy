import { expect, test } from "@playwright/test";

import { API_URL, PASSWORD, apiToken, createStudent, loginViaForm } from "./helpers";

// A1 / A2 / B1: the classic /lektion pages showed the old edition and are switched off (owner, 2026-12-26). The book lesson on /weg
// has no way back to them, and every old link lands on the same section there. B2 keeps them. Local stack only.

test("A1, A2 and B1 open only as book lessons", async ({ page }) => {
  const student = await createStudent();
  await loginViaForm(page, student, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  const bearer = await apiToken(student, PASSWORD);
  const firstLesson = async (level: string): Promise<string> => {
    const res = await fetch(`${API_URL}/api/v1/lms/levels/${level}`, { headers: { Authorization: `Bearer ${bearer}` } });
    expect(res.status).toBe(200);
    return (await res.json()).lessons[0].id;
  };

  for (const level of ["A1", "A2", "B1"]) {
    const id = await firstLesson(level);
    await page.goto(`/weg/${id}`);
    await expect(page.getByTestId("weg-lesson")).toHaveAttribute("data-level", level);
    await page.locator('[data-testid="weg-tab"][data-sheet="grammatik"]').click();
    await expect(page.getByTestId("weg-classic")).toHaveCount(0);

    for (const [classic, sheet] of [["", "video"], ["/lesen", "lesen"], ["/grammatik", "grammatik"], ["/video-unterricht", "video"]]) {
      await page.goto(`/lektion/${id}${classic}`);
      await expect(page).toHaveURL(new RegExp(`/weg/${id}`));
      await expect(page.getByTestId("weg-sheet")).toHaveAttribute("data-sheet", sheet);
      await expect(page.getByTestId("lms-lesson")).toHaveCount(0);
    }
  }

  // the redirect replaces the history entry: "back" leaves the lesson instead of bouncing on it
  const id = await firstLesson("A2");
  await page.goto("/kurse");
  await expect(page.getByTestId("weg-map")).toBeVisible();
  await page.goto(`/lektion/${id}/hoeren`);
  await expect(page.getByTestId("weg-sheet")).toHaveAttribute("data-sheet", "hoeren");
  await page.goBack();
  await expect(page).toHaveURL(/\/kurse$/);

  // B2 was not asked for: its classic page stays
  const b2 = await firstLesson("B2");
  await page.goto(`/weg/${b2}`);
  await page.getByTestId("weg-classic").click();
  await expect(page).toHaveURL(new RegExp(`/lektion/${b2}$`));
  await expect(page.getByTestId("lms-lesson")).toBeVisible();
});
