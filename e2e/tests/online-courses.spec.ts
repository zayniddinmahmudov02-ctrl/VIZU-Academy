import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, useLanguage } from "./helpers";

/** Online Kurslar end to end on the local stack (never production): the admin creates a course from an announcement banner, publishes
 * and changes the price; a student opens it from the dashboard, pays by card transfer (masked card), gets access only after the
 * approval and finds it in "Mening kurslarim"; the admin sees the payment and enrolls / removes a student by hand; the teacher sees
 * only the own course, its students and manages materials. Seed (teachers): D:\vz_tmp\work\tm_e2e_seed.py. */

const TEACHER = "tm-teacher@example.com";
const OTHER_TEACHER = "tm-teacher2@example.com";
const RUN = Date.now().toString(36).slice(-5);
const TITLE = `E2E Online kurs ${RUN}`;

test.describe.configure({ mode: "serial" });

let courseId = "";
let buyer = "";

async function login(page: Page, email: string) {
  await loginViaForm(page, email, PASSWORD);
  await page.waitForURL((u) => !u.pathname.startsWith("/login"), { timeout: 20_000 });
  await useLanguage(page, "uz");
}

async function adminLogin(page: Page) {
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

async function api(method: string, path: string, bearer: string, body?: unknown) {
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method, headers: { Authorization: `Bearer ${bearer}`, ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return { status: res.status, json: await res.json().catch(() => null) };
}

async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

test.describe("online courses", () => {
  test.beforeEach(({}, info) => test.skip(info.project.name !== "desktop", "the flow runs once on desktop; the phone layout has its own test"));

  test("admin: creates the course from an announcement, publishes it, changes the price, adds a material", async ({ page }) => {
    test.setTimeout(120_000);
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    const banner = await api("POST", "/admin/advertisements", admin, {
      title: `E2E e'lon ${RUN}`, description: "Yangi online guruh ochiladi.", target_url: "https://example.com/elon", is_active: false,
    });
    expect(banner.status, JSON.stringify(banner.json)).toBe(201);

    await adminLogin(page);
    await page.goto("/admin/online-kurse");
    const row = page.getByTestId("admin-announcement").filter({ hasText: `E2E e'lon ${RUN}` });
    await row.getByTestId("announcement-create").click({ timeout: 20_000 });
    const form = page.getByTestId("admin-course-form");
    await expect(form.getByTestId("oc-title")).toHaveValue(`E2E e'lon ${RUN}`);
    await expect(form.getByTestId("oc-description")).toHaveValue("Yangi online guruh ochiladi.");
    await form.getByTestId("oc-title").fill(TITLE);
    await form.getByTestId("oc-teacher").selectOption({ label: "Malika Karimova" });
    await form.getByTestId("oc-level").selectOption("B1");
    await form.getByTestId("oc-price").fill("300000");
    await form.getByTestId("oc-duration_weeks").fill("8");
    await form.getByTestId("oc-lesson_count").fill("24");
    await form.getByTestId("oc-save").click();

    await expect(page).toHaveURL(/\/admin\/online-kurse\/[0-9a-f-]{36}$/, { timeout: 20_000 });
    courseId = page.url().split("/").pop()!;
    await expect(page.getByTestId("course-sale-status")).toHaveText("Entwurf");
    // a draft is invisible to students
    const student = await apiToken(await createStudent(), PASSWORD);
    expect((await api("GET", `/online-courses/${courseId}`, student)).status).toBe(404);
    expect((await api("GET", `/admin/online-courses/${courseId}/students`, student)).status).toBe(403);

    await page.getByTestId("course-publish").click();
    await expect(page.getByTestId("course-sale-status")).toHaveText("Im Verkauf");

    await page.getByTestId("course-tab-edit").click();
    await page.getByTestId("oc-price").fill("350000");
    await page.getByTestId("oc-save").click();
    await expect(page.getByTestId("course-saved")).toBeVisible();

    await page.getByTestId("course-tab-materials").click();
    const materials = page.getByTestId("materials-manager");
    await materials.getByTestId("material-file").setInputFiles({ name: "blatt.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4 e2e") });
    await materials.getByTestId("material-title").fill("Arbeitsblatt 1");
    await materials.getByTestId("material-add").click();
    await expect(materials.getByTestId("material-row")).toHaveCount(1);
  });

  test("student: dashboard button, course, card payment; access opens only after the approval", async ({ page }) => {
    test.setTimeout(150_000);
    buyer = await createStudent();
    await login(page, buyer);
    await page.goto("/dashboard");
    const quick = page.locator('[data-testid="hub-card"][data-card="online-courses"]');
    await expect(quick.locator("h3")).toHaveText("Online Kurslar", { timeout: 20_000 });
    await quick.click();
    await expect(page).toHaveURL(/\/online-kurse$/);
    const card = page.getByTestId("online-card").filter({ hasText: TITLE });
    await expect(card).toHaveCount(1, { timeout: 20_000 });
    await expect(card.getByTestId("online-card-teacher")).toContainText("Malika Karimova");
    await expect(card.getByTestId("online-card-level")).toHaveText("B1");
    await expect(card.getByTestId("online-card-facts")).toContainText("8 hafta");
    await expect(card.getByTestId("online-card-facts")).toContainText("24 ta dars");
    await expect(card.getByTestId("online-card-price")).toContainText("350 000");
    await expect(card.getByTestId("online-card-announcement")).toHaveCount(0); // the linked banner is inactive

    // "Kursga yozilish" under the card opens the payment window: note, whole card number, receipt upload, to the administrator
    await card.getByTestId("online-card-enroll").click();
    const modal = page.getByTestId("payment-modal");
    const payment = modal.getByTestId("payment-form");
    await expect(payment.getByTestId("payment-join-note")).toContainText("To'lov chekini yuklang va kurs guruhiga qo'shilasiz", { timeout: 20_000 });
    await expect(payment.getByTestId("payment-card-number").first()).toContainText(/\d{4} \d{4} \d{4} 9145/);
    await payment.getByTestId("payment-file").setInputFiles({ name: "chek.png", mimeType: "image/png",
      buffer: Buffer.from("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082", "hex") });
    await payment.getByTestId("payment-submit").click();
    await expect(modal.getByTestId("payment-sent")).toContainText("kurs guruhiga qo'shilasiz", { timeout: 20_000 });
    await modal.getByTestId("modal-close").click();
    await expect(card.getByTestId("online-card-enrollment")).toHaveText("To'lov tekshirilmoqda");
    await expect(card.getByTestId("online-card-enroll")).toHaveCount(0); // no second payment
    await card.getByTestId("online-card-details").click();
    await expect(page.getByTestId("online-my-status")).toHaveText("To'lov tekshirilmoqda", { timeout: 20_000 });
    await expect(page.getByTestId("online-materials-locked")).toBeVisible();

    const token = await apiToken(buyer, PASSWORD);
    expect((await api("GET", `/online-courses/${courseId}`, token)).json.materials).toBeNull();
    expect((await api("POST", `/my-teacher/courses/${courseId}/enroll`, token)).status).not.toBe(200);
    const checkout = await api("GET", `/my-teacher/courses/${courseId}/checkout`, token);
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    const approved = await api("POST", `/admin/vizu-pay/orders/${checkout.json.pending_order.id}/approve`, admin);
    expect(approved.status, JSON.stringify(approved.json)).toBe(200);

    await page.reload();
    await expect(page.getByTestId("online-my-status")).toHaveText("Faol", { timeout: 20_000 });
    await expect(page.getByTestId("online-classroom")).toHaveAttribute("href", /\/groups\//);
    // the approval added the student to the course group
    const groups = await api("GET", "/groups/my", token);
    expect(JSON.stringify(groups.json)).toContain(TITLE);
    const material = page.getByTestId("material-row").filter({ hasText: "Arbeitsblatt 1" });
    const download = page.waitForEvent("download");
    await material.getByTestId("material-open").click();
    expect((await download).suggestedFilename()).toBe("Arbeitsblatt 1.pdf");

    await page.goto("/kurse");
    await expect(page.getByTestId("my-online-course").filter({ hasText: TITLE })).toBeVisible({ timeout: 20_000 });
  });

  test("admin: sees the payment, enrolls and removes a student by hand", async ({ page }) => {
    test.setTimeout(90_000);
    const second = await createStudent();
    await adminLogin(page);
    // in the student view the admin sees the same button and payment window as a preview (nothing can be sent)
    await page.evaluate(() => localStorage.setItem("vizu-active-panel", "student"));
    await useLanguage(page, "uz");
    await page.goto("/online-kurse");
    await page.getByTestId("online-card").filter({ hasText: TITLE }).getByTestId("online-card-enroll").click({ timeout: 20_000 });
    await expect(page.getByTestId("payment-student-only")).toBeVisible();
    await expect(page.getByTestId("payment-submit")).toBeDisabled();
    await page.getByTestId("payment-modal").getByTestId("modal-close").click();
    await useLanguage(page, "de"); // the admin panel follows the chosen language too
    await page.goto(`/admin/online-kurse/${courseId}`);
    const paid = page.getByTestId("admin-student-row").filter({ hasText: "Bezahlt" });
    await expect(paid).toHaveCount(1, { timeout: 20_000 });
    await expect(paid).toContainText("350 000");
    await expect(paid.getByTestId("admin-student-access")).toContainText("Ja");

    await page.getByTestId("assign-login").fill(second);
    await page.getByTestId("assign-reason").fill("Stipendium");
    await page.getByTestId("assign-submit").click();
    const manual = page.getByTestId("admin-student-row").filter({ hasText: "Manuell" });
    await expect(manual).toHaveCount(1);
    await manual.getByTestId("admin-student-end").click();
    await page.getByTestId("end-reason").fill("Auf Wunsch beendet");
    await page.getByTestId("end-confirm").click();
    await expect(manual.getByTestId("admin-student-access")).toContainText("Nein");

    page.once("dialog", (d) => void d.accept());
    await page.getByTestId("course-delete").click();
    await expect(page.getByTestId("course-action-error")).toBeVisible(); // purchases: archive only
  });

  test("teacher: only the own course, its students and materials", async ({ page, browser }) => {
    test.setTimeout(90_000);
    await login(page, TEACHER);
    await page.goto("/teacher/meine-kurse");
    const own = page.getByTestId("own-course").filter({ hasText: TITLE });
    await expect(own).toHaveCount(1, { timeout: 20_000 });
    await own.getByTestId("own-course-roster").click();
    await expect(page.getByTestId("course-roster").getByTestId("roster-row")).toHaveCount(2);
    await page.getByTestId("roster-dialog").getByTestId("modal-close").click();
    await own.getByTestId("own-course-materials").click();
    const dialog = page.getByTestId("materials-dialog");
    await dialog.getByTestId("material-kind").selectOption("text");
    await dialog.getByTestId("material-title").fill("Uy vazifasi");
    await dialog.getByTestId("material-body").fill("5-mashqni bajaring.");
    await dialog.getByTestId("material-add").click();
    await expect(dialog.getByTestId("material-row")).toHaveCount(2);

    const context = await browser.newContext();
    const other = await context.newPage();
    await login(other, OTHER_TEACHER);
    await other.goto("/teacher/meine-kurse");
    await expect(other.getByTestId("teacher-courses-manager")).toBeVisible({ timeout: 20_000 });
    await expect(other.getByTestId("own-course").filter({ hasText: TITLE })).toHaveCount(0);
    const token = await apiToken(OTHER_TEACHER, PASSWORD);
    for (const path of ["students", "materials"]) expect((await api("GET", `/teacher/market/courses/${courseId}/${path}`, token)).status).toBe(404);
    expect((await api("GET", "/admin/online-courses", token)).status).toBe(403);
    await context.close();

    // closed sales: gone from the catalog, the buyer keeps the course
    const admin = await apiToken(ADMIN.email, ADMIN.password);
    expect((await api("POST", `/admin/online-courses/${courseId}/close`, admin)).status).toBe(200);
    const fresh = await apiToken(await createStudent(), PASSWORD);
    expect((await api("GET", "/online-courses", fresh)).json.items.map((i: { id: string }) => i.id)).not.toContain(courseId);
    const kept = await api("GET", `/online-courses/${courseId}`, await apiToken(buyer, PASSWORD));
    expect([kept.status, kept.json.access]).toEqual([200, true]);
    expect((await api("POST", `/admin/online-courses/${courseId}/archive`, admin)).status).toBe(200); // keep later runs clean
  });
});

test("phone: dashboard button and the course pages fit the screen", async ({ page }, info) => {
  test.skip(info.project.name === "desktop", "phone layout");
  test.setTimeout(90_000);
  await login(page, await createStudent());
  await page.goto("/dashboard");
  await expect(page.locator('[data-testid="hub-card"][data-card="online-courses"]')).toBeVisible({ timeout: 20_000 });
  await noHorizontalScroll(page);
  await page.goto("/online-kurse");
  await expect(page.getByTestId("online-catalog")).toBeVisible({ timeout: 20_000 });
  await noHorizontalScroll(page);
  const first = page.getByTestId("online-card-title").first();
  if (await first.count()) {
    await first.click();
    await expect(page.getByTestId("online-course")).toBeVisible();
    await noHorizontalScroll(page);
  }
});
