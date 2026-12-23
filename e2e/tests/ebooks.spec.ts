import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, createStudent, loginViaForm } from "./helpers";

// E-books (2026-12-23) against the local stack: the Bibliothek card lives on /e-books, the shelf "VIZU-BOOKS JAVONI" shows "Tayyorlovda" for a level without a
// book, and a level book uploaded through the admin Bibliothek (access "Mit Kurs") is LOCKED for a student without that course. Everything is removed again.
const TAG = `EB${Date.now().toString(36)}`;
const LEVEL = "C1";
const PDF = Buffer.from("%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R/Size 4>>\n%%EOF\n", "latin1");

async function adminToken() {
  const res = await fetch(`${API_URL}/api/v1/auth/login`, { method: "POST", headers: { "Content-Type": "application/json", "X-Forwarded-For": `10.98.${Math.floor(Math.random() * 250)}.${Math.floor(Math.random() * 250)}` }, body: JSON.stringify({ email: ADMIN.email, password: ADMIN.password }) });
  expect(res.status).toBe(200);
  return (await res.json()).access_token as string;
}
async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

test.describe.serial("E-books", () => {
  let student = "";
  test.beforeAll(async () => { student = await createStudent(); });
  test.afterAll(async () => {
    const bearer = await adminToken();
    const list = await (await fetch(`${API_URL}/api/v1/admin/medien/books?q=${TAG}&page_size=50`, { headers: { Authorization: `Bearer ${bearer}` } })).json();
    for (const b of list.items ?? []) await fetch(`${API_URL}/api/v1/admin/medien/books/${b.id}`, { method: "DELETE", headers: { Authorization: `Bearer ${bearer}` } });
  });

  test("admin uploads a level book through the Bibliothek dialog (access: with course)", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "de" }, version: 0 })));
    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/medien/bibliothek");
    await page.getByTestId("book-new").click();
    const d = page.getByTestId("book-dialog");
    await d.getByTestId("f-title").fill(`${TAG} Level ${LEVEL}`);
    await d.getByTestId("f-access").selectOption("COURSE");
    await expect(d.getByTestId("f-course-hint")).toBeVisible();
    await expect(d.getByTestId("f-price")).toHaveCount(0);
    await page.getByTestId("book-save").click(); // no level yet
    await expect(page.getByTestId("book-note")).toContainText("Niveau");
    await d.getByTestId("f-level").selectOption(LEVEL);
    await d.getByTestId("f-status").selectOption("PUBLISHED");
    await d.getByTestId("book-pdf-file").setInputFiles({ name: "level.pdf", mimeType: "application/pdf", buffer: PDF });
    await page.getByTestId("book-save").click();
    await expect(page.getByTestId("book-note")).toHaveText("Gespeichert.", { timeout: 30_000 });
    await page.getByTestId("book-close").click();
    await page.getByTestId("books-search").fill(TAG);
    await expect(page.getByTestId("book-row").filter({ hasText: `Mit Kurs ${LEVEL}` })).toHaveCount(1);
  });

  test("student: shelf shows Tayyorlovda, a locked level book with the course CTA, and no Bibliothek card on Medien", async ({ page, isMobile }) => {
    await loginViaForm(page, student, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 })));
    await page.goto("/medien");
    await expect(page.getByTestId("medien-card-library")).toHaveCount(0);
    await expect(page.getByTestId("medien-card-music")).toBeVisible();

    await page.goto("/e-books");
    await expect(page.getByTestId("ebooks-page")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("ebooks-card-library")).toBeVisible();
    await expect(page.getByTestId("ebooks-shelf")).toContainText("VIZU-BOOKS JAVONI");
    for (const level of ["A1", "A2", "B1", "B2", "C1"]) await expect(page.getByTestId(`ebook-slot-${level}`)).toBeVisible();
    const a1 = page.getByTestId("ebook-slot-A1");
    await expect(a1).toHaveAttribute("data-state", "SOON");
    await expect(a1.getByTestId("ebook-ribbon-A1")).toHaveText("Tayyorlovda");
    const book = page.getByTestId(`ebook-slot-${LEVEL}`);
    await expect(book).toHaveAttribute("data-state", "LOCKED");
    await expect(book.getByTestId(`ebook-buy-${LEVEL}`)).toHaveAttribute("href", new RegExp(`offer=${LEVEL}`));
    await noHorizontalScroll(page);

    await book.getByTestId(`ebook-link-${LEVEL}`).click();
    await expect(page.getByTestId("book-detail")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("book-buy-course")).toBeVisible();
    await expect(page.getByTestId("book-buy")).toHaveCount(0);
    await expect(page.getByTestId("book-read")).toHaveCount(0);
    await noHorizontalScroll(page);
    if (!isMobile) await expect(page.getByRole("link", { name: "E-books" }).first()).toBeVisible();
  });

  test("the Bibliothek card on E-books opens the Bibliothek", async ({ page }) => {
    await loginViaForm(page, student, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.goto("/e-books");
    await page.getByTestId("ebooks-card-library").click();
    await expect(page).toHaveURL(/\/medien\/bibliothek/);
  });
});
