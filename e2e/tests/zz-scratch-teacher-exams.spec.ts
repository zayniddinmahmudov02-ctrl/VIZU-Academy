import { readFileSync } from "node:fs";

import { expect, test, type Page } from "@playwright/test";

import { ADMIN, loginViaForm, useLanguage } from "./helpers";

// SCRATCH (not committed): browser check of Teacher Panel → Prüfungen on the throwaway stack.
const SEED = JSON.parse(readFileSync(process.env.E2E_EXAMS_SEED!, "utf8")) as Record<string, string>;
const SHOTS = process.env.E2E_EXAMS_SHOTS!;
test.describe.configure({ mode: "serial" });

/** The dev server hydrates late: a click before that submits the form natively (?identifier=…) — wait, and retry. */
async function signIn(page: Page, email: string) {
  for (let attempt = 0; attempt < 4; attempt++) {
    await page.goto("/login");
    await page.waitForLoadState("networkidle").catch(() => undefined);
    await page.waitForTimeout(attempt === 0 ? 3000 : 7000);
    await loginViaForm(page, email, SEED.password);
    try {
      await page.waitForURL((u) => !u.pathname.startsWith("/login") || u.searchParams.has("identifier") === false && u.pathname === "/login/verify", { timeout: 15_000 });
      return;
    } catch {
      if (await page.getByPlaceholder("Admin paroli").count()) return;
    }
  }
  throw new Error("sign-in did not complete");
}

async function teacher(page: Page, email: string, lang: "de" | "uz" = "de") {
  await signIn(page, email);
  await page.waitForURL((u) => !u.pathname.startsWith("/login"), { timeout: 30_000 });
  await useLanguage(page, lang);
}

async function admin(page: Page) {
  await signIn(page, SEED.sa);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"), { timeout: 30_000 });
  await useLanguage(page, "de");
}

const rows = (page: Page) => page.locator('[data-testid="exam-attempt-row"]:visible, [data-testid="exam-attempt-card"]:visible');
const shot = (page: Page, name: string, project: string) => page.screenshot({ path: `${SHOTS}/${project}-${name}.png`, fullPage: true });
const multilevelCard = (page: Page) => page.locator('[data-testid="exam-type-card"]', { hasText: "TE Multilevel" });

test("teacher A: overview lists the real exam types with counts, nothing invented", async ({ page }, info) => {
  await teacher(page, SEED.tcA);
  await page.goto("/teacher/pruefungen");
  await expect(page.getByTestId("exam-type-grid")).toBeVisible({ timeout: 60_000 });
  const cards = page.getByTestId("exam-type-card");
  await expect(cards).toHaveCount(3); // Multilevel, Goethe, the VIZU level check — whatever exists, nothing else
  const ml = multilevelCard(page);
  await expect(ml.getByTestId("exam-students")).toHaveText("2"); // Sara + Tom (Sami is not in Anna's group)
  await expect(ml.getByTestId("exam-attempts")).toHaveText("3");
  await expect(ml.getByTestId("exam-awaiting")).toHaveText("2");
  await expect(ml.getByTestId("exam-evaluated")).toHaveText("0");
  await expect(ml.getByTestId("exam-average")).toHaveText("—"); // nothing evaluated yet: a dash, not 0
  await expect(page.getByTestId("exam-scope")).toContainText("deiner Gruppen");
  await shot(page, "01-overview", info.project.name);
});

test("teacher A: the list, tabs, search, filters", async ({ page }, info) => {
  await teacher(page, SEED.tcA);
  await page.goto("/teacher/pruefungen");
  await multilevelCard(page).click();
  await expect(page.getByTestId("exam-attempts-panel")).toBeVisible();
  await expect(rows(page)).toHaveCount(3);
  await page.getByTestId("exam-tab-AWAITING_EVALUATION").click();
  await expect(rows(page)).toHaveCount(2);
  await page.getByTestId("exam-tab-IN_PROGRESS").click();
  await expect(rows(page)).toHaveCount(1);
  await page.getByTestId("exam-tab-EVALUATED").click();
  await expect(page.getByTestId("exam-attempts-empty")).toBeVisible();
  await page.getByTestId("exam-tab-ALL").click();
  await page.getByTestId("exam-search").fill("tom");
  await expect(rows(page)).toHaveCount(1);
  await expect(rows(page).first()).toContainText("Tom Beide");
  await page.getByTestId("exam-search").fill("");
  await page.getByTestId("exam-filter-section").selectOption("SPRECHEN");
  await expect(page.getByTestId("exam-filter-section-status")).toHaveValue("AWAITING_EVALUATION");
  await expect(rows(page)).toHaveCount(2);
  await shot(page, "02-list", info.project.name);
});

test("teacher A: opens the profile, validates, evaluates Teil by Teil", async ({ page }, info) => {
  await teacher(page, SEED.tcA);
  await page.goto("/teacher/pruefungen");
  await multilevelCard(page).click();
  await page.getByTestId("exam-tab-AWAITING_EVALUATION").click();
  await expect(rows(page)).toHaveCount(2); // wait for the refetch: the previous list stays on screen until then
  const row = rows(page).filter({ hasText: "Sara Schüler" });
  await row.getByTestId("open-profile").click();
  await expect(page.getByTestId("exam-attempt-profile")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("profile-student-name")).toHaveText("Sara Schüler");
  await expect(page.getByTestId("profile-student-id")).toHaveText(/[0-9a-f-]{36}/);
  await expect(page.getByTestId("profile-exam-level")).toHaveText("B1–C1");
  await expect(page.getByTestId("profile-attempt-number")).toHaveText("Versuch 1");
  for (const s of ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"]) await expect(page.getByTestId(`exam-section-${s}`)).toBeVisible();
  await expect(page.getByTestId("exam-section-SPRECHEN").getByTestId("exam-status")).toHaveText("Wartet auf Bewertung");
  await expect(page.getByTestId("exam-section-SPRECHEN").getByTestId("section-score")).toHaveText("—"); // not scored: a dash, never 0
  await expect(page.getByTestId("exam-section-LESEN").getByTestId("section-score")).toHaveText("60 / 75");
  await expect(page.getByTestId("speaking-teil")).toHaveCount(4);
  await shot(page, "03-profile", info.project.name);

  // Lesen: open a Teil — the question, the answer, the correct answer, the points
  await page.getByTestId("exam-section-LESEN").locator("details").first().locator("summary").click();
  await expect(page.getByTestId("exam-section-LESEN").getByTestId("question-row").first()).toBeVisible();

  // the recording is loaded only on demand
  await expect(page.getByTestId("recording-audio")).toHaveCount(0);
  await page.getByTestId("recording-load").first().click();
  await expect(page.getByTestId("recording-audio")).toHaveCount(1);

  const form = page.getByTestId("speaking-evaluation-form");
  await expect(form).toBeVisible();
  await expect(page.getByTestId("raw-total")).toContainText("—");
  // invalid values are refused before any request
  await page.getByTestId("teil-points-1.1").fill("6");
  await expect(form).toContainText("Höchstens 5");
  await page.getByTestId("teil-points-3").fill("7");
  await expect(form).toContainText("Höchstens 6");
  await page.getByTestId("teil-points-2").fill("2.3");
  await expect(form).toContainText("Nur in Schritten von 0,5");
  await expect(page.getByTestId("speaking-save")).toBeDisabled();
  for (const [k, v] of [["1.1", "4"], ["1.2", "3,5"], ["2", "5"], ["3", "5.5"]]) await page.getByTestId(`teil-points-${k}`).fill(v);
  await page.getByTestId("teil-note-1.1").fill("kurz");
  await page.getByTestId("speaking-feedback").fill("Gut gemacht");
  await expect(page.getByTestId("raw-total")).toContainText("18");
  await expect(page.getByTestId("converted-total")).toContainText("64");
  await shot(page, "04-form-filled", info.project.name);
  await page.getByTestId("speaking-save").click();
  await expect(page.getByTestId("evaluation-saved")).toBeVisible({ timeout: 20_000 });
  const speaking = page.getByTestId("exam-section-SPRECHEN");
  await expect(speaking.getByTestId("section-score")).toHaveText("64 / 75");
  await expect(speaking.getByTestId("exam-status")).toHaveText("Bewertet");
  await expect(speaking.getByTestId("section-evaluator")).toContainText("Anna Lehrer");
  await expect(speaking.getByTestId("speaking-teil-score").first()).toContainText("4 / 5");
  await expect(page.getByTestId("profile-evaluators")).toContainText("Anna Lehrer");
  await expect(page.getByTestId("profile-total")).toContainText("/ 300");
  await shot(page, "05-evaluated", info.project.name);

  // back to the list: the attempt is in "Bewertet" now and the card counts it
  await page.getByTestId("exam-back").click();
  await expect(page.getByTestId("exam-attempts-panel")).toBeVisible();
  await page.getByTestId("exam-tab-EVALUATED").click();
  await expect(rows(page)).toHaveCount(1);
  await expect(rows(page).first()).toContainText("Anna Lehrer");
  await expect(multilevelCard(page).getByTestId("exam-evaluated")).toHaveText("1");
  await expect(multilevelCard(page).getByTestId("exam-awaiting")).toHaveText("1");
  await shot(page, "06-list-evaluated", info.project.name);
});

test("teacher B: sees Sami + Tom only and cannot open or replace a colleague's evaluation", async ({ page }) => {
  await teacher(page, SEED.tcB);
  await page.goto("/teacher/pruefungen");
  await expect(page.getByTestId("exam-type-grid")).toBeVisible({ timeout: 60_000 });
  await multilevelCard(page).click();
  await expect(rows(page).filter({ hasText: "Sara Schüler" })).toHaveCount(0); // Sara belongs to Anna's group only
  await expect(rows(page).filter({ hasText: "Tom Beide" })).toHaveCount(1); // Tom is in both groups
  await page.goto(`/teacher/pruefungen/${SEED.pending_stA}`);
  await expect(page.getByTestId("exam-attempt-not-found")).toBeVisible({ timeout: 30_000 });
  // Tom's attempt (Sprechen pending): the evaluation of Teacher A for Sara is not Tom's; Tom is still unevaluated → can_evaluate
  await page.goto(`/teacher/pruefungen/${SEED.pending_stAB}`);
  await expect(page.getByTestId("speaking-evaluation-form")).toBeVisible({ timeout: 30_000 });
});

test("super admin: sees every student, a former result is marked and kept, Goethe A1 and the level check are read-only", async ({ page }, info) => {
  await admin(page);
  await page.goto("/teacher/pruefungen");
  await expect(page.getByTestId("exam-type-grid")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("exam-scope")).toContainText("Administrator");
  await multilevelCard(page).click();
  await expect(rows(page).filter({ hasText: "Sami Zweiter" })).toHaveCount(2); // the former-scheme result + the free score
  await page.goto(`/teacher/pruefungen/${SEED.legacy_stB}`);
  await expect(page.getByTestId("needs-teil-review")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("exam-section-SPRECHEN").getByTestId("section-score")).toHaveText("45 / 75"); // kept as it was
  await expect(page.getByTestId("speaking-evaluation-form")).toBeVisible();
  await expect(page.getByTestId("teil-points-1.1")).toHaveValue(""); // never pre-filled from the former structure
  await shot(page, "07-legacy-admin", info.project.name);
  await page.goto(`/teacher/pruefungen/${SEED.goethe_stAB}`);
  await expect(page.getByTestId("evaluate-blocked")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("speaking-evaluation-form")).toHaveCount(0);
  await page.goto(`/teacher/pruefungen/${SEED.vizu_stA}`);
  await expect(page.getByTestId("exam-attempt-profile")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("exam-section-SCHREIBEN").getByTestId("vizu-section")).toContainText("Zur Bewertungsseite");
  await expect(page.getByTestId("exam-section-LESEN").getByTestId("section-score")).toHaveText("70 / 100"); // the level check has its own 0–100 scale
  await page.goto("/teacher/pruefungen");
  await page.locator('[data-testid="exam-type-card"][data-exam-key="vizu"]').click();
  await expect(rows(page)).toHaveCount(2);
  await shot(page, "08-vizu-list", info.project.name);
});

test("uzbek labels and no horizontal scroll", async ({ page }, info) => {
  await teacher(page, SEED.tcA, "uz");
  await page.goto("/teacher/pruefungen");
  await expect(page.getByTestId("exam-type-grid")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("teacher-page-title")).toHaveText("Imtihonlar");
  await expect(page.getByTestId("exam-scope")).toContainText("guruh");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  await multilevelCard(page).click();
  await expect(rows(page).first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  await rows(page).first().getByTestId("open-profile").click();
  await expect(page.getByTestId("exam-attempt-profile")).toBeVisible({ timeout: 30_000 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  await shot(page, "09-uz-profile", info.project.name);
});
