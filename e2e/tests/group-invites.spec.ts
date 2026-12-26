import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

/** Group invite link → join → the group appears by itself; inviting people from inside a running video lesson; deleting the group.
 * Local stack only. Needs the teacher vr-teacher@example.com (video_e2e_seed.py) and a local LiveKit server, like video-rooms.spec.ts. */

const TEACHER = "vr-teacher@example.com";
const FAKE_MEDIA = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"];

test.use({ launchOptions: { args: FAKE_MEDIA }, permissions: ["camera", "microphone"] });

/** Fills the login form of the page we are on (keeps ?next=). The sign-in pages are Uzbek only. */
async function signIn(page: Page, email: string) {
  await page.getByPlaceholder("Elektron pochta yoki +998 90 123 45 67").fill(email);
  await page.getByPlaceholder("Parol", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Kirish", exact: true }).click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"), { timeout: 20_000 });
}

async function noSideScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
}

async function joinFromPrejoin(page: Page) {
  await expect(page.getByTestId("prejoin-preview")).toBeVisible({ timeout: 25_000 });
  await page.getByTestId("video-join").click();
  await expect(page.getByTestId("meeting")).toBeVisible({ timeout: 20_000 });
}

test("invite link into a group, invitation from inside the video lesson, deleting the group", async ({ page, browser }, info) => {
  test.setTimeout(180_000);
  const name = `E2E Invite ${info.project.name} ${Date.now().toString(36)}`;
  const studentEmail = await createStudent();
  const guestEmail = await createStudent();
  await useLanguage(page, "uz");
  page.on("dialog", (d) => void d.accept());

  // the teacher creates a group and gets its invite link (no join code any more)
  await page.goto("/login");
  await signIn(page, TEACHER);
  await page.goto("/teacher/groups");
  await page.getByTestId("new-group").click();
  await page.getByTestId("group-form").locator("input[required]").fill(name);
  await page.getByTestId("group-form").locator('button[type="submit"]').click();
  const link = await page.getByTestId("group-created").getByTestId("group-link").inputValue();
  expect(link).toContain("/group-invite/");
  await noSideScroll(page);

  // a signed-out visitor is sent to the login page and comes back to the invitation
  const sctx = await browser.newContext({ viewport: page.viewportSize() ?? undefined, permissions: ["camera", "microphone"] });
  const s = await sctx.newPage();
  await useLanguage(s, "uz");
  await s.goto(new URL(link).pathname);
  await s.waitForURL(/\/login\?next=%2Fgroup-invite%2F/, { timeout: 20_000 });
  await signIn(s, studentEmail);
  await expect(s.getByTestId("group-invite-name")).toHaveText(name, { timeout: 20_000 });
  await noSideScroll(s);
  await s.getByTestId("group-invite-join").click();
  await s.waitForURL(/\/groups\/[0-9a-f-]{36}$/, { timeout: 20_000 });
  const gid = s.url().split("/").pop()!;
  await s.goto("/groups");
  await expect(s.getByTestId("group-card").filter({ hasText: name })).toBeVisible();
  await expect(s.getByTestId("group-join-hint")).toBeVisible();
  await expect(s.locator("main input")).toHaveCount(0); // no code field
  await noSideScroll(s);
  // opening the same link again only says "already a member"
  await s.goto(new URL(link).pathname);
  await expect(s.getByTestId("group-invite-open")).toBeVisible();
  await expect(s.getByTestId("group-invite-join")).toHaveCount(0);
  // a changed token opens nothing
  await s.goto(`${new URL(link).pathname.slice(0, -4)}AAAA`);
  await expect(s.getByTestId("group-invite-invalid")).toBeVisible();

  // the teacher starts a video lesson and invites from inside the room
  await page.goto(`/teacher/groups/${gid}?tab=video`);
  await page.getByTestId("video-title").fill(`Jonli dars ${name}`);
  await page.getByTestId("video-create").click();
  await page.waitForURL(/\/video-room\//, { timeout: 20_000 });
  await joinFromPrejoin(page);
  await noSideScroll(page);
  await page.getByTestId("meeting-invite").click();
  await expect(page.getByTestId("invite-dialog")).toBeVisible();
  await page.getByTestId("invite-create").click();
  const videoLink = await page.getByTestId("invite-dialog").getByTestId("invite-link").first().inputValue();
  expect(videoLink).toContain("/video-invite/");
  await page.getByTestId("invite-dialog").getByRole("button", { name: "×" }).click();
  await expect(page.getByTestId("invite-dialog")).toHaveCount(0);

  // somebody outside the group opens that link and joins the lesson; participants get no invite button
  const gctx = await browser.newContext({ viewport: page.viewportSize() ?? undefined, permissions: ["camera", "microphone"] });
  const g = await gctx.newPage();
  await useLanguage(g, "uz");
  await g.goto(new URL(videoLink).pathname);
  await g.waitForURL(/\/login\?next=/, { timeout: 20_000 });
  await signIn(g, guestEmail);
  await g.getByTestId("invite-join").click();
  await g.waitForURL(/\/video-room\//, { timeout: 20_000 });
  await joinFromPrejoin(g);
  await expect(g.getByTestId("meeting-invite")).toHaveCount(0);
  await expect(page.getByTestId("meeting-count")).toContainText("2", { timeout: 20_000 });

  // the teacher deletes the group: it is gone for both sides and the running lesson closes
  await page.goto("/teacher/groups");
  const row = page.getByRole("row").filter({ hasText: name });
  await row.getByTestId("group-row-delete").click();
  await expect(row).toHaveCount(0, { timeout: 20_000 });
  await expect(g.getByTestId("meeting")).toHaveCount(0, { timeout: 30_000 });
  await s.goto("/groups");
  await expect(s.getByTestId("group-join-hint")).toBeVisible();
  await expect(s.getByTestId("group-card").filter({ hasText: name })).toHaveCount(0);
  const res = await fetch(`${API_URL}/api/v1/groups/invite/preview`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
  expect(res.status).toBe(401);

  await sctx.close();
  await gctx.close();
});

async function createGroup(token: string, name: string): Promise<{ id: string; path: string }> {
  const res = await fetch(`${API_URL}/api/v1/groups`, {
    method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify({ name, level: "A1" }),
  });
  expect(res.status).toBe(201);
  const body = await res.json();
  return { id: body.group.id, path: body.invite.path };
}

test("settings tab: pause, renew and delete; the admin deletes a blocked group", async ({ page, browser, isMobile }, info) => {
  test.setTimeout(150_000);
  const tag = `${info.project.name} ${Date.now().toString(36)}`;
  const teacher = await apiToken(TEACHER, PASSWORD);
  const own = await createGroup(teacher, `E2E Settings ${tag}`);
  const blocked = await createGroup(teacher, `E2E Blocked ${tag}`);
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  expect((await fetch(`${API_URL}/api/v1/groups/${blocked.id}`, {
    method: "PATCH", headers: { Authorization: `Bearer ${admin}`, "Content-Type": "application/json" }, body: JSON.stringify({ status: "blocked" }),
  })).status).toBe(200);
  const studentEmail = await createStudent();
  page.on("dialog", (d) => void d.accept());
  await useLanguage(page, "uz");
  await page.goto("/login");
  await signIn(page, TEACHER);

  await page.goto(`/teacher/groups/${own.id}?tab=settings`);
  const card = page.getByTestId("invite-settings");
  await expect(card.getByTestId("group-link")).toHaveValue(new RegExp(`${own.path}$`));
  await noSideScroll(page);

  const sctx = await browser.newContext({ viewport: page.viewportSize() ?? undefined });
  const s = await sctx.newPage();
  await useLanguage(s, "uz");
  await s.goto("/login");
  await signIn(s, studentEmail);

  // paused: the link says so; active again: it works; a new link ends the old one
  await card.getByRole("button", { name: "Havolani to'xtatish" }).click();
  await expect(card.getByRole("button", { name: "Havolani faollashtirish" })).toBeVisible();
  await s.goto(own.path);
  await expect(s.getByTestId("group-invite-invalid")).toContainText("vaqtincha");
  await card.getByRole("button", { name: "Havolani faollashtirish" }).click();
  await expect(card.getByRole("button", { name: "Havolani to'xtatish" })).toBeVisible();
  await s.goto(own.path);
  await expect(s.getByTestId("group-invite-join")).toBeVisible();
  await card.getByTestId("group-link-new").click();
  await expect(card.getByTestId("group-link")).not.toHaveValue(new RegExp(`${own.path}$`));
  await s.goto(own.path);
  await expect(s.getByTestId("group-invite-invalid")).toBeVisible();

  await page.getByTestId("group-delete").click();
  await page.waitForURL(/\/teacher\/groups$/, { timeout: 20_000 });
  await expect(page.getByRole("row").filter({ hasText: `E2E Settings ${tag}` })).toHaveCount(0);

  if (!isMobile) {
    const actx = await browser.newContext({ viewport: { width: 1400, height: 900 } });
    const a = await actx.newPage();
    a.on("dialog", (d) => void d.accept());
    await useLanguage(a, "de");
    await loginViaForm(a, ADMIN.email, ADMIN.password);
    await a.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await a.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(a).toHaveURL(/\/admin/);
    await a.goto("/admin/groups");
    const row = a.getByRole("row").filter({ hasText: `E2E Blocked ${tag}` });
    await expect(row).toContainText("Gesperrt");
    await row.getByTestId("admin-group-delete").click();
    await expect(row).toHaveCount(0, { timeout: 20_000 });
    await actx.close();
  }
  await sctx.close();
});
