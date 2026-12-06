import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm } from "./helpers";

// Free Mock Modelltest rewards for completed course levels (local stack only). The rules are enabled through the Super Admin API,
// the rewards are granted by hand (reason + audit) — the natural path (finish the course -> medal -> reward) is covered by the backend
// integration tests (tests/test_mock_rewards.py), finishing a whole level here would need every lesson of A1 / B1.
// Checks: A1 reward opens the Goethe A1 tests only (Multilevel stays locked), B1 adds the Multilevel tests (cumulative), revoke
// locks again, a duplicate grant is refused, other students are unaffected, students / anonymous cannot use the admin endpoints,
// the reward card (uz + de) and the card badge, the admin panel, and no horizontal scroll on phones.

async function api(method: string, path: string, bearer: string | null, body?: unknown) {
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method, headers: { ...(bearer ? { Authorization: `Bearer ${bearer}` } : {}), ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return { status: res.status, json: await res.json().catch(() => null) };
}

const MR = "/admin/achievements/mock-rewards";
const REASON = "E2E Belohnung (lokal)";

async function noHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
}

async function setLang(page: Page, lang: "uz" | "de") {
  await page.evaluate((l) => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: l }, version: 0 })), lang);
  await page.reload();
}

async function studentLogin(page: Page, email: string) {
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
}

async function adminLogin(page: Page) {
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

let admin = "";

async function userId(email: string): Promise<string> {
  const me = await api("GET", "/users/me", await apiToken(email, PASSWORD));
  expect(me.status).toBe(200);
  return me.json.id as string;
}

async function exams(email: string, path: "/goethe-a1/exams" | "/multilevel-exam/exams") {
  const res = await api("GET", path, await apiToken(email, PASSWORD));
  expect(res.status).toBe(200);
  return res.json as { number: number; is_locked: boolean; reward_unlocked: boolean }[];
}

test.beforeAll(async () => {
  admin = await apiToken(ADMIN.email, ADMIN.password);
  const rules = await api("GET", `${MR}/rules`, admin);
  expect(rules.status, JSON.stringify(rules.json)).toBe(200);
  for (const level of ["A1", "B1"]) {
    const medal = (rules.json.medals as { id: string; condition_params: { level?: string } }[]).find((m) => m.condition_params?.level === level);
    expect(medal, `seeded medal for ${level}`).toBeTruthy();
    const res = await api("PUT", `${MR}/rules/${level}`, admin, { achievement_id: medal!.id, is_enabled: true });
    expect(res.status, JSON.stringify(res.json)).toBe(200);
  }
});

test.afterAll(async () => {
  for (const level of ["A1", "B1"]) await api("PUT", `${MR}/rules/${level}`, admin, { is_enabled: false });
});

test.describe.serial("free mock rewards for completed courses", () => {
  test.skip(({ isMobile }) => isMobile, "the full flow runs once on desktop; the phone layout has its own test");
  let s = "";
  let other = "";
  let sid = "";
  let a1Id = "";

  test.beforeAll(async () => {
    s = await createStudent();
    other = await createStudent();
    sid = await userId(s);
  });

  test("before any reward: tests 2+ are locked, the reward card shows locked levels", async ({ page }) => {
    for (const e of (await exams(s, "/goethe-a1/exams")).filter((x) => x.number >= 2)) expect(e.is_locked).toBe(true);
    for (const e of (await exams(s, "/multilevel-exam/exams")).filter((x) => x.number >= 2)) expect(e.is_locked).toBe(true);
    const mine = await api("GET", "/achievements/mock-rewards", await apiToken(s, PASSWORD));
    expect(mine.status).toBe(200);
    expect(mine.json.active_count).toBe(0);
    await studentLogin(page, s);
    await page.goto("/achievements");
    await expect(page.getByTestId("mock-rewards")).toBeVisible();
    await expect(page.locator('[data-testid="mock-reward"][data-state="ACTIVE"]')).toHaveCount(0);
  });

  test("authorization: students and anonymous users cannot use the admin endpoints", async () => {
    const token = await apiToken(s, PASSWORD);
    for (const [method, path, body] of [["GET", `${MR}/rules`], ["GET", `${MR}/entitlements`], ["GET", `${MR}/backfill/plan`],
      ["POST", `${MR}/grant`, { user_id: sid, course_level: "A1", reason: REASON }], ["PUT", `${MR}/rules/A1`, { is_enabled: false }]] as const) {
      expect((await api(method, path, token, body)).status, `${method} ${path}`).toBe(403);
      expect((await api(method, path, null, body)).status, `${method} ${path} anonymous`).toBe(401);
    }
    expect((await api("GET", "/achievements/mock-rewards", null)).status).toBe(401);
  });

  test("A1 reward opens the Goethe A1 tests, not the Multilevel tests, and only for that student", async ({ page }) => {
    const bad = await api("POST", `${MR}/grant`, admin, { user_id: sid, course_level: "A1", reason: "x" });
    expect(bad.status, "a reason is mandatory").toBe(422);
    const granted = await api("POST", `${MR}/grant`, admin, { user_id: sid, course_level: "A1", reason: REASON });
    expect(granted.status, JSON.stringify(granted.json)).toBe(201);
    a1Id = granted.json.id;
    expect((await api("POST", `${MR}/grant`, admin, { user_id: sid, course_level: "A1", reason: REASON })).status, "duplicate").toBe(409);

    const goethe = await exams(s, "/goethe-a1/exams");
    expect(goethe.every((e) => !e.is_locked && e.reward_unlocked)).toBe(true);
    for (const e of (await exams(s, "/multilevel-exam/exams")).filter((x) => x.number >= 2)) expect(e.is_locked, "wrong level stays locked").toBe(true);
    for (const e of (await exams(other, "/goethe-a1/exams")).filter((x) => x.number >= 2)) expect(e.is_locked, "other student").toBe(true);

    await studentLogin(page, s);
    await page.goto("/achievements");
    const card = page.locator('[data-testid="mock-reward"][data-level="A1"]');
    await expect(card).toHaveAttribute("data-state", "ACTIVE");
    await expect(card.getByTestId("mock-reward-open")).toHaveAttribute("href", "/vorbereitung/goethe-a1");
    await expect(card.getByTestId("mock-reward-type")).toBeVisible();
    await expect(page.locator('[data-testid="mock-reward"][data-level="B1"]')).toHaveAttribute("data-state", "LOCKED");
    await setLang(page, "uz");
    await expect(page.getByTestId("mock-reward-free").first()).toHaveText(/BEPUL/);
    await setLang(page, "de");
    await expect(page.getByTestId("mock-reward-free").first()).toHaveText(/KOSTENLOS/);
    await card.getByTestId("mock-reward-open").click();
    await expect(page).toHaveURL(/\/vorbereitung\/goethe-a1/);
    await expect(page.getByTestId("goethe-exam-2").getByTestId("exam-reward-badge")).toBeVisible();
  });

  test("B1 reward adds the Multilevel tests; A1 stays (cumulative)", async ({ page }) => {
    expect((await api("POST", `${MR}/grant`, admin, { user_id: sid, course_level: "B1", reason: REASON })).status).toBe(201);
    expect((await exams(s, "/multilevel-exam/exams")).every((e) => !e.is_locked && e.reward_unlocked)).toBe(true);
    expect((await exams(s, "/goethe-a1/exams")).every((e) => !e.is_locked)).toBe(true);
    const mine = await api("GET", "/achievements/mock-rewards", await apiToken(s, PASSWORD));
    expect(mine.json.active_count).toBe(2);
    await studentLogin(page, s);
    await page.goto("/vorbereitung/multilevel");
    await expect(page.getByTestId("multilevel-exam-2")).toHaveAttribute("data-access", /OPEN|PREPARING/);
    await expect(page.getByTestId("multilevel-exam-2").getByTestId("exam-reward-badge")).toBeVisible();
  });

  test("admin panel lists the rewards and the history; revoking needs a reason and locks the tests again", async ({ page }) => {
    await adminLogin(page);
    await page.goto("/admin/achievements");
    await expect(page.getByTestId("admin-mock-rewards")).toBeVisible();
    await expect(page.getByTestId("mr-rule-A1")).toBeVisible();
    await expect(page.getByTestId("mr-enabled-A1")).toBeChecked();
    await page.getByTestId("mr-search").fill(s);
    await expect(page.getByTestId("mr-row")).toHaveCount(2);

    expect((await api("POST", `${MR}/entitlements/${a1Id}/revoke`, admin, { reason: "x" })).status, "reason too short").toBe(422);
    await page.getByTestId("mr-revoke-reason").fill("E2E Widerruf (lokal)");
    await page.locator('[data-testid="mr-row"][data-level="A1"]').getByTestId("mr-revoke").click();
    await expect(page.locator('[data-testid="mr-row"][data-level="A1"]')).toHaveAttribute("data-status", "REVOKED");
    for (const e of (await exams(s, "/goethe-a1/exams")).filter((x) => x.number >= 2)) expect(e.is_locked).toBe(true);
    expect((await exams(s, "/multilevel-exam/exams")).every((e) => !e.is_locked), "B1 reward intact").toBe(true);
    expect((await api("POST", `${MR}/entitlements/${a1Id}/revoke`, admin, { reason: "E2E Widerruf" })).status, "already revoked").toBe(409);

    const history = await api("GET", `${MR}/entitlements/${a1Id}/history`, admin);
    expect((history.json as { action: string }[]).map((h) => h.action)).toEqual(expect.arrayContaining(["GRANTED", "REVOKED"]));
  });

  test("the backfill dry run writes nothing", async () => {
    const before = await api("GET", `${MR}/entitlements?size=100`, admin);
    const plan = await api("GET", `${MR}/backfill/plan`, admin);
    expect(plan.status).toBe(200);
    expect(plan.json.plan_id).toBeTruthy();
    expect((await api("POST", `${MR}/backfill/apply`, admin, { plan_id: "wrong-plan", reason: REASON })).status).toBe(409);
    const after = await api("GET", `${MR}/entitlements?size=100`, admin);
    expect(after.json.total).toBe(before.json.total);
  });
});

test("phone layout: the reward card and the Goethe A1 cards have no horizontal scroll", async ({ page }) => {
  const email = await createStudent();
  expect((await api("POST", `${MR}/grant`, admin, { user_id: await userId(email), course_level: "A1", reason: REASON })).status).toBe(201);
  await studentLogin(page, email);
  await page.goto("/achievements");
  await expect(page.locator('[data-testid="mock-reward"][data-state="ACTIVE"]')).toHaveCount(1);
  await noHorizontalScroll(page);
  await page.goto("/vorbereitung/goethe-a1");
  await expect(page.getByTestId("goethe-a1")).toBeVisible();
  await noHorizontalScroll(page);
});
