import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, openMapLevel, useLanguage } from "./helpers";

// Course enrollment (Kursga yozilish → payment states → cancel → manual grant → "Mening kurslarim") and video lesson invitation links
// (teacher creates / copies / revokes; a new visitor registers and lands back on the invitation; joins that lesson only).
// Local stack only. Needs D:\vz_tmp\work\video_e2e_seed.py on vizu_gcr_e2e and a local LiveKit (like video-rooms.spec.ts).

const TEACHER = "vr-teacher@example.com";
const TEACHER_PASSWORD = "Geheim123!";
const GROUP = "E2E Video Gruppe";
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64");

const uz = (page: Page) =>
  page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 })));
const noScroll = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);

async function api(path: string, token: string, init: RequestInit = {}) {
  const res = await fetch(`${API_URL}/api/v1${path}`, { ...init, headers: { Authorization: `Bearer ${token}`, ...(init.headers ?? {}) } });
  return { status: res.status, json: await res.json().catch(() => null) };
}

async function adminLogin(page: Page) {
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

test.describe("course enrollment", () => {
  test("enroll button, pending request, cancel, manual grant, access on the map", async ({ page, browser }, info) => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    await loginViaForm(page, email, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await uz(page);
    await page.goto("/kurse");
    await openMapLevel(page, "A2");
    const a2 = page.getByTestId("weg-sale");
    await expect(a2.getByTestId("lms-level-price")).toBeVisible();
    await a2.getByTestId("lms-level-enroll").click();
    await expect(page).toHaveURL(/\/purchases\/video-courses\?offer=A2/);
    await expect(page.getByRole("button", { name: "Buyurtmani yuborish" })).toBeVisible();  // checkout opened

    const form = new FormData();
    form.append("plan", "A2");
    form.append("payment_method", "UZCARD");
    form.append("proof", new Blob([PNG], { type: "image/png" }), "chek.png");
    expect((await api("/vizu-pay/orders", token, { method: "POST", body: form })).status).toBe(200);

    await page.goto("/kurse");
    await openMapLevel(page, "A2");
    await expect(a2.getByTestId("lms-level-payment")).toHaveAttribute("data-payment", "PENDING");
    await expect(a2.getByTestId("lms-level-enroll")).toHaveCount(0);

    await page.goto("/purchases/video-courses");
    const row = page.getByTestId("order-row").first();
    await expect(row).toHaveAttribute("data-state", "PENDING");
    page.once("dialog", (d) => d.accept());
    await row.getByTestId("order-cancel").click();
    await expect(row).toHaveAttribute("data-state", "CANCELLED");
    await expect(row.getByTestId("order-retry")).toBeVisible();
    await noScroll(page);
    await page.goto("/kurse");
    await openMapLevel(page, "A2");
    await expect(a2.getByTestId("lms-level-payment")).toHaveAttribute("data-payment", "CANCELLED");
    await expect(a2.getByTestId("lms-level-enroll")).toBeVisible();

    if (info.project.name !== "desktop") return;  // admin screens are checked on desktop
    const admin = await browser.newContext();
    const ap = await admin.newPage();
    await adminLogin(ap);
    await ap.goto("/admin/payments");
    await ap.getByRole("tab", { name: "Course Enrollments" }).click();
    await ap.getByTestId("grant-login").fill(email);
    await ap.getByTestId("grant-offer").selectOption("A1");
    await ap.getByTestId("grant-reason").fill("E2E qo'lda ochish");
    await ap.getByTestId("grant-submit").click();
    await expect(ap.getByTestId("grant-message")).toContainText("Zugang eröffnet");
    await ap.getByTestId("enrollments-search").fill(email);
    await ap.getByTestId("enrollments-level").selectOption("A1");
    await expect(ap.getByTestId("enrollment-revoke")).toHaveCount(1);

    // the granted level is open on the map: "Mening kurslarim" no longer exists, the level panel carries the access line
    await page.goto("/kurse");
    await openMapLevel(page, "A1");
    await expect(a2).toHaveAttribute("data-status", "ACTIVE");
    await expect(a2.getByTestId("lms-level-enroll")).toHaveCount(0);

    ap.once("dialog", (d) => d.accept("E2E bekor"));
    await ap.getByTestId("enrollment-revoke").click();
    await expect(ap.getByTestId("enrollment-revoke")).toHaveCount(0);
    await page.reload();
    await openMapLevel(page, "A1");
    await expect(a2).toHaveAttribute("data-status", "PURCHASE_REQUIRED");
    await admin.close();
  });
});

test.describe("video lesson invitations", () => {
  test("teacher link → visitor registers → returns → joins; revoke closes it", async ({ page, browser }) => {
    const teacher = await apiToken(TEACHER, TEACHER_PASSWORD);
    const groups: { items: { id: string; name: string }[] } = (await api("/groups/teaching?page_size=100", teacher)).json;
    const group = groups.items.find((g) => g.name === GROUP)!;
    expect(group, "seed the E2E database first (video_e2e_seed.py)").toBeTruthy();
    const title = `Taklif darsi ${Date.now()}`;
    const rooms = (await api(`/groups/${group.id}/video-rooms`, teacher)).json;
    if (rooms.live) await api(`/video-rooms/${rooms.live.id}/end`, teacher, { method: "POST" });
    const created = await api(`/groups/${group.id}/video-rooms`, teacher, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, description: "Mavzu: Perfekt", start_now: true }),
    });
    expect(created.status).toBe(201);

    await loginViaForm(page, TEACHER, TEACHER_PASSWORD);
    await expect(page).toHaveURL(/\/teacher/);
    await uz(page);
    await page.goto("/teacher");
    await page.getByTestId("teacher-invite-button").click();
    await page.getByTestId("invite-room").selectOption({ label: `${title} — ${GROUP} · LIVE` });
    await page.getByTestId("invite-create").click();
    const row = page.getByTestId("invite-row").filter({ hasText: title });
    await expect(row.getByTestId("invite-status")).toHaveText("Faol");
    const link = await row.getByTestId("invite-link").inputValue();
    expect(link).toMatch(/\/video-invite\/[A-Za-z0-9_-]{40,}$/);
    await expect(row.getByTestId("invite-telegram")).toHaveAttribute("href", /^https:\/\/t\.me\/share\/url\?url=/);
    await noScroll(page);

    const visitor = await browser.newContext();
    const vp = await visitor.newPage();
    await useLanguage(vp, "uz");  // the visitor's own platform language (the sign-in pages are Uzbek anyway)
    await vp.goto(link);
    await expect(vp).toHaveURL(/\/login\?next=%2Fvideo-invite%2F/);
    await vp.getByRole("link", { name: "Ro'yxatdan o'tish" }).click();
    await expect(vp).toHaveURL(/\/register\?next=/);
    await vp.getByPlaceholder("Ism", { exact: true }).fill("Mehmon");
    await vp.waitForTimeout(1500);  // regression: the page transition used to remount the page ~1 s later and wipe the input
    await expect(vp.getByPlaceholder("Ism", { exact: true })).toHaveValue("Mehmon");
    await vp.getByPlaceholder("Familiya", { exact: true }).fill("Talaba");
    await vp.getByPlaceholder("Elektron pochta yoki +998 90 123 45 67").fill(`guest-${Date.now()}@example.com`);
    await vp.getByPlaceholder("Parol", { exact: true }).fill(PASSWORD);
    await vp.getByPlaceholder("Parolni qayta kiriting").fill(PASSWORD);
    await vp.getByRole("button", { name: "Hisob yaratish" }).click();
    await expect(vp).toHaveURL(/\/verify-phone/); // phone verification is offered once and can be skipped
    await vp.getByTestId("verify-skip").click();
    await expect(vp).toHaveURL(/\/video-invite\//);
    await expect(vp.getByTestId("invite-title")).toHaveText(title);
    await expect(vp.getByTestId("invite-teacher")).toContainText("Tara");
    await expect(vp.getByTestId("invite-description")).toHaveText("Mavzu: Perfekt");
    await noScroll(vp);
    await vp.getByTestId("invite-join").click();
    await expect(vp).toHaveURL(/\/video-room\//);

    await page.reload();
    await row.getByTestId("invite-participants-toggle").click();
    await expect(row.getByTestId("invite-participants")).toContainText("Mehmon Talaba");
    page.once("dialog", (d) => d.accept());
    await row.getByTestId("invite-revoke").click();
    await expect(row.getByTestId("invite-status")).toHaveText("Bekor qilingan");

    await vp.goto(link);
    await expect(vp.getByTestId("invite-unusable")).toContainText("bekor qilingan", { timeout: 15_000 });
    await expect(vp.getByTestId("invite-join")).toHaveCount(0);
    await visitor.close();
    await api(`/video-rooms/${created.json.id}/end`, teacher, { method: "POST" });
  });
});
