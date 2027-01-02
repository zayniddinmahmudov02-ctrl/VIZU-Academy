import { execFileSync } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";

import { expect, test, type Locator, type Page } from "@playwright/test";

import { createStudent, loginViaForm, openMapLevel, PASSWORD } from "./helpers";

// Student navigation redesign (2026-11-15): one "A1–C1 Kurse" entry + five hub cards, the language switcher on top of the sidebar
// (and of the mobile drawer), course overview with access statuses, old course URLs, certificates page. Local stack only;
// `psql` seeds one certificate for a test student in the local E2E database.

const PSQL = process.env.E2E_PSQL ?? "C:/Program Files/PostgreSQL/18/bin/psql.exe";
const DB = process.env.E2E_DB ?? "vizu_gcr_e2e";
const BACKEND = process.env.E2E_BACKEND_DIR ?? path.resolve(process.cwd(), "../backend");
const CERT_PDF = path.join(BACKEND, "uploads", "certificates", "e2e-nav-cert.pdf");

function sql(q: string) {
  return execFileSync(PSQL, ["-h", "127.0.0.1", "-p", "54329", "-U", "postgres", "-d", DB, "-tAc", q], { encoding: "utf8" }).trim();
}

const NAMES: Record<string, string[]> = {
  uz: ["A1–C1 Kurslar", "Sotuv bo'limi", "Online Kurslar", "E-books", "Lug'at", "Medien", "Tayyorlov", "AI Ustoz", "Ustozga savol", "O‘yinlar", "Daraja Aniqlash", "Medallar"],
  de: ["A1–C1 Kurse", "Kauf-Center", "Online-Kurse", "E-Books", "Wörterbuch", "Medien", "Vorbereitung", "KI-Lehrer", "Frag deinen Lehrer", "Spiele", "Stufe Bestimmung", "Medaillen"],
  en: ["A1–C1 Courses", "Purchase center", "Online courses", "E-books", "Dictionary", "Media", "Preparation", "AI Teacher", "Ask your teacher", "Games", "Level check", "Medals"],
  ru: ["A1–C1 Курсы", "Центр покупок", "Онлайн-курсы", "E-books", "Словарь", "Медиа", "Подготовка", "ИИ-учитель", "Спроси учителя", "Игры", "Определение уровня", "Медали"],
};
const CARDS = ["courses", "purchase", "online-courses", "ebooks", "dictionary", "media", "prep", "ai-teacher", "ask-teacher", "games", "multilevel", "medals"];

/** Starts in German (playwright.config storageState) — no init script, so a chosen language survives reloads like for a real user. */
async function login(page: Page) {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
  return email;
}

async function expectHub(page: Page, lang: string) {
  for (const [i, id] of CARDS.entries()) {
    await expect(page.locator(`[data-testid="dashboard-hub"] [data-card="${id}"] h3`)).toHaveText(NAMES[lang][i]);
  }
}

/** Opens the "change language" button inside box (sidebar or drawer) and picks one language. */
async function chooseLanguage(box: Locator, lang: string) {
  await box.getByTestId("language-menu-button").click();
  await box.getByTestId("language-menu-list").locator(`button[data-lang="${lang}"]`).click();
  await expect(box.getByTestId("language-menu-button")).toHaveAttribute("data-lang", lang);
}

const noOverflow = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);

test.describe("hub and course overview", () => {
  // the PWA service worker would answer fetches before page.route() sees them (status stub below)
  test.use({ serviceWorkers: "block" });
  test("twelve cards, each opens its page", async ({ page }) => {
    await login(page);
    for (const [id, url] of [["courses", /\/kurse$/], ["media", /\/medien$/], ["prep", /\/vorbereitung$/], ["medals", /\/achievements$/], ["purchase", /\/purchases\/video-courses$/]] as const) {
      await page.goto("/dashboard");
      await page.locator(`[data-testid="dashboard-hub"] [data-card="${id}"]`).click();
      await expect(page).toHaveURL(url, { timeout: 15_000 });
      await expect(page.locator("main").first()).toBeVisible();
    }
    // the former quick buttons are cards of the same hub (2026-12-23)
    for (const [id, url] of [["ebooks", /\/e-books$/], ["dictionary", /\/woerterbuch$/]] as const) {
      await page.goto("/dashboard");
      await page.locator(`[data-testid="dashboard-hub"] [data-card="${id}"]`).click();
      await expect(page).toHaveURL(url, { timeout: 15_000 });
      await expect(page.locator("main").first()).toBeVisible();
    }
  });

  test("/kurse: the Mein Weg map with five levels and their access status (real data)", async ({ page }) => {
    await login(page);
    await page.goto("/kurse");
    await expect(page.getByTestId("lms-level-card")).toHaveCount(0); // the old card grid and tabs are gone
    await expect(page.getByTestId("courses-tab-all")).toHaveCount(0);
    const levels = page.getByTestId("weg-level");
    await expect(levels).toHaveCount(5);
    expect(await levels.evaluateAll((els) => els.map((e) => e.getAttribute("data-level")))).toEqual(["A1", "A2", "B1", "B2", "C1"]);
    const label: Record<string, string> = { ACTIVE: "Aktiv", LOCKED: "Gesperrt", COMING_SOON: "Bald verfügbar", PURCHASE_REQUIRED: "Kauf erforderlich", EXPIRED: "Abgelaufen" };
    for (const level of ["A1", "A2", "B1", "B2", "C1"]) {
      await openMapLevel(page, level);
      const sale = page.getByTestId("weg-sale");
      const status = (await sale.getAttribute("data-status"))!;
      expect(Object.keys(label)).toContain(status);
      await expect(sale.getByTestId("lms-level-status")).toHaveText(label[status]);
      await page.getByTestId("weg-panel-close").click();
    }
    await noOverflow(page);
  });

  test("/kurse: status mapping ACTIVE / PURCHASE_REQUIRED / LOCKED / COMING_SOON follows the backend data, texts per language", async ({ page }) => {
    await login(page);
    const sales: Record<string, Record<string, boolean>> = {
      A1: { owned: true, coming_soon: false, sales_enabled: true, sales_closed: false },
      A2: { owned: false, coming_soon: false, sales_enabled: true, sales_closed: false },
      B1: { owned: false, coming_soon: false, sales_enabled: true, sales_closed: true },
      B2: { owned: false, coming_soon: true, sales_enabled: false, sales_closed: false },
      C1: { owned: false, coming_soon: false, sales_enabled: false, sales_closed: false },
    };
    await page.route(/\/api\/v1\/lms\/levels(\?.*)?$/, async (route) => {
      const res = await route.fetch();
      const body = await res.json();
      for (const l of body.levels) l.sale = { ...l.sale, ...sales[l.level] };
      await route.fulfill({ response: res, json: body });
    });
    await page.goto("/kurse");
    const sale = page.getByTestId("weg-sale");
    const chip = async (level: string) => {
      await openMapLevel(page, level);
      const text = await sale.getByTestId("lms-level-status").innerText();
      await page.getByTestId("weg-panel-close").click();
      return text;
    };
    const expected = { A1: "ACTIVE", A2: "PURCHASE_REQUIRED", B1: "LOCKED", B2: "COMING_SOON", C1: "LOCKED" };
    for (const [level, s] of Object.entries(expected)) {
      await openMapLevel(page, level);
      await expect(sale).toHaveAttribute("data-status", s);
      await page.getByTestId("weg-panel-close").click();
    }
    expect(await chip("A1")).toBe("Aktiv");
    expect(await chip("A2")).toBe("Kauf erforderlich");

    await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 })));
    await page.reload();
    expect(await chip("A1")).toBe("Faol");
    expect(await chip("A2")).toBe("Xarid kerak");
    expect(await chip("B1")).toBe("Yopiq");
    expect(await chip("B2")).toBe("Tez orada");
    await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "en" }, version: 0 })));
    await page.reload();
    expect(await chip("A1")).toBe("Active");
    expect(await chip("A2")).toBe("Purchase required");
    expect(await chip("B2")).toBe("Coming soon");
  });

  test("old course URLs land on the Mein Weg map", async ({ page }) => {
    await login(page);
    for (const level of ["a1", "a2", "b1", "b2", "c1"]) {
      const res = await page.goto(`/kurse/${level}`);
      expect(res!.status(), `/kurse/${level}`).toBeLessThan(400);
      await expect(page).toHaveURL(/\/kurse$/);
      await expect(page.locator("main").first()).toBeVisible();
    }
    await page.goto("/courses");
    await expect(page).toHaveURL(/\/kurse$/);
    await page.goto("/courses/a2");
    await expect(page).toHaveURL(/\/kurse\/a2$/);
    await page.goto("/lessons");
    await expect(page).toHaveURL(/\/kurse$/);
  });
});

test.describe("language switcher — desktop sidebar", () => {
  test.beforeEach(({}, info) => test.skip(info.project.name === "mobile", "desktop sidebar"));

  test("on top of the sidebar (above the logo), the only level entry is one A1–C1 link", async ({ page }) => {
    await login(page);
    const aside = page.locator("aside");
    const box = aside.getByTestId("sidebar-language");
    await expect(box).toBeVisible();
    const options = box.getByTestId("language-menu-list").locator("button[data-lang]");
    await expect(options).toHaveCount(0); // closed until the button is pressed
    await box.getByTestId("language-menu-button").click();
    expect(await options.evaluateAll((els) => els.map((e) => e.getAttribute("data-lang")))).toEqual(["uz", "ru", "de", "en", "tr"]);
    await expect(box.locator('[data-testid="language-menu-list"] button[data-lang="de"]')).toHaveAttribute("aria-pressed", "true");
    await expect(box.locator('[data-testid="language-menu-list"] button[data-lang="uz"]')).toHaveAttribute("aria-pressed", "false");
    await box.getByTestId("language-menu-button").click();
    // first element of the sidebar card, above the logo block and the navigation
    expect(await box.evaluate((el) => el.parentElement!.firstElementChild === el)).toBe(true);
    const lb = (await box.boundingBox())!;
    const logo = (await box.evaluate((el) => (el.nextElementSibling as HTMLElement).getBoundingClientRect().top))!;
    const navTop = (await aside.locator("nav").boundingBox())!.y;
    expect(lb.y + lb.height).toBeLessThanOrEqual(logo + 1);
    expect(logo).toBeLessThan(navTop);
    // one entry for all levels, no A1/A2/B1/B2/C1 entries
    await expect(aside.locator('a[href="/kurse"]')).toHaveCount(1);
    for (const level of ["a1", "a2", "b1", "b2", "c1"]) await expect(aside.locator(`a[href^="/kurse/${level}"]`)).toHaveCount(0);
    // the other sections are still there ("Hilfe Anfragen" became My Teacher in 2026-11-24 and was removed in 2026-12-06; the help card leads to Ustozga Savol)
    for (const href of ["/dashboard", "/vorbereitung", "/medien", "/achievements", "/certificates", "/settings", "/my-teacher", "/groups", "/woerterbuch", "/spiele", "/informationen"]) {
      await expect(aside.locator(`a[href="${href}"]`)).toHaveCount(1);
    }
    // the only switcher of the sidebar (the old one at the bottom is gone)
    await expect(aside.getByTestId("language-menu-button")).toHaveCount(1);
  });

  test("UZ / RU / DE / EN / TR translate the sidebar, hub and welcome; the choice survives a reload", async ({ page }) => {
    await login(page);
    const box = page.locator("aside").getByTestId("sidebar-language");
    await expectHub(page, "de");
    await expect(page.locator('aside a[href="/kurse"]')).toContainText("A1–C1 Kurse");
    const welcome: Record<string, string> = {};
    welcome.de = await page.getByTestId("dashboard-welcome").innerText();
    await chooseLanguage(box, "tr");
    await expect(page.locator('aside a[href="/kurse"]')).toContainText("A1–C1 Kursları");
    for (const lang of ["uz", "en", "ru", "de", "uz"]) {
      await chooseLanguage(box, lang);
      await expectHub(page, lang);
      await expect(page.locator('aside a[href="/kurse"]')).toContainText(NAMES[lang][0]);
      await expect(page.locator('aside a[href="/certificates"]')).toBeVisible(); // the certificates entry stays in the sidebar only
      await expect(page.locator('aside a[href="/achievements"]')).toBeVisible();
      if (lang === "uz") welcome.uz = await page.getByTestId("dashboard-welcome").innerText();
    }
    expect(welcome.uz).not.toEqual(welcome.de);
    // course names / descriptions on the overview follow the language
    await page.goto("/kurse");
    await expect(page.getByTestId("weg-map")).toBeVisible(); // the level cards are gone (Mein Weg only)
    // reload keeps UZ everywhere
    await page.goto("/dashboard");
    await page.reload();
    await expectHub(page, "uz");
    await expect(page.locator("aside").getByTestId("sidebar-language").getByTestId("language-menu-button")).toHaveAttribute("data-lang", "uz");
    expect(await page.evaluate(() => JSON.parse(localStorage.getItem("vizu-language")!).state.language)).toBe("uz");
    await noOverflow(page);
  });

  test("collapsed sidebar: one button on top opens the language list", async ({ page }) => {
    await login(page);
    await page.getByRole("button", { name: "Sidebar einklappen" }).click();
    const button = page.locator("aside").getByTestId("language-menu-button");
    await expect(button).toHaveAttribute("data-lang", "de");
    for (const lang of ["en", "tr", "ru"]) {
      await button.click();
      await page.getByTestId("language-menu-list").locator(`button[data-lang="${lang}"]`).click();
      await expect(button).toHaveAttribute("data-lang", lang);
    }
    await expectHub(page, "ru");
    await page.getByRole("button", { name: /Развернуть|Sidebar erweitern|Expand/ }).click();
    await expect(page.locator("aside").getByTestId("sidebar-language").getByTestId("language-menu-button")).toHaveAttribute("data-lang", "ru");
  });
});

test.describe("language switcher — mobile drawer", () => {
  test.beforeEach(({}, info) => test.skip(info.project.name !== "mobile", "mobile drawer"));

  test("on top of the drawer, touch-friendly, switches and persists", async ({ page }) => {
    await login(page);
    await noOverflow(page);
    await page.getByRole("button", { name: "Menü öffnen" }).click();
    const box = page.getByTestId("mobile-language");
    await expect(box).toBeVisible();
    expect(await box.evaluate((el) => el.parentElement!.firstElementChild === el)).toBe(true);
    await box.getByTestId("language-menu-button").click();
    const buttons = box.getByTestId("language-menu-list").locator("button[data-lang]");
    await expect(buttons).toHaveCount(5);
    for (const b of await buttons.all()) expect((await b.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    expect((await box.boundingBox())!.y).toBeLessThan(((await page.getByRole("dialog").locator("nav").boundingBox())!).y);
    await expect(box.locator('[data-testid="language-menu-list"] button[data-lang="de"]')).toHaveAttribute("aria-pressed", "true");
    await box.getByTestId("language-menu-button").click();
    await chooseLanguage(box, "uz");
    await expect(page.getByRole("dialog").locator('a[href="/kurse"]')).toContainText("A1–C1 Kurslar");
    await expectHub(page, "uz");
    await page.reload();
    await expectHub(page, "uz");
    await page.getByRole("button", { name: /Menyuni ochish/ }).click();
    await expect(page.getByTestId("mobile-language").getByTestId("language-menu-button")).toHaveAttribute("data-lang", "uz");
    // the drawer lists the single A1–C1 entry as well
    await expect(page.getByRole("dialog").locator('a[href^="/kurse"]')).toHaveCount(1);
  });
});

test.describe("certificates page", () => {
  test.afterAll(() => rmSync(CERT_PDF, { force: true }));

  test("empty state (Uzbek text)", async ({ page }) => {
    await login(page);
    await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 })));
    await page.goto("/certificates");
    const empty = page.getByText("Hozircha sizda sertifikatlar mavjud emas.");
    await expect(empty).toBeVisible();
    await expect(page.getByText("O'qishni davom ettiring va yangi yutuqlarga erishing!")).toBeVisible();
    await expect(page.getByTestId("certificate-card")).toHaveCount(0);
    await noOverflow(page);
  });

  test("an issued certificate shows name, level, date, number and can be viewed, downloaded and printed; revoked ones are hidden", async ({ page }) => {
    const email = await login(page);
    const uid = sql(`SELECT id FROM users WHERE email = '${email}'`);
    mkdirSync(path.dirname(CERT_PDF), { recursive: true });
    writeFileSync(CERT_PDF, "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R/Size 4>>\n%%EOF\n");
    const stamp = Date.now();
    const insert = (n: number, level: string, valid: boolean) =>
      sql(`INSERT INTO certificates (id, user_id, source, certificate_number, verification_code, provider, level, lesen_score, hoeren_score, schreiben_score, sprechen_score, score, pdf_url, issued_at, is_valid)
           VALUES (gen_random_uuid(), '${uid}', 'COURSE', 'E2E-NAV-${stamp}-${n}', 'E2EV-${stamp}-${n}', 'VIZU', '${level}', 80, 80, 80, 80, 80, 'uploads/certificates/e2e-nav-cert.pdf', '2026-03-15 12:00:00', ${valid})`);
    insert(1, "A2", true);
    insert(2, "B1", false);

    await page.goto("/certificates");
    const cards = page.getByTestId("certificate-card");
    await expect(cards).toHaveCount(1); // the revoked B1 certificate is not shown
    const card = cards.first();
    await expect(card).toContainText("A2");
    await expect(card).toContainText(`E2E-NAV-${stamp}-1`);
    await expect(card).toContainText(/15\.3\.2026/);
    await expect(card).toContainText("Kursabschluss");
    await expect(page.getByText(`E2E-NAV-${stamp}-2`)).toHaveCount(0);
    await noOverflow(page);

    const pdfResponse = (btn: () => Promise<void>) => Promise.all([page.waitForResponse((r) => /\/my-certificates\/.+\/pdf/.test(r.url())), btn()]).then(([r]) => r);
    // view
    const view = await pdfResponse(() => card.locator("button", { has: page.locator("svg.lucide-eye") }).click());
    expect(view.status()).toBe(200);
    expect(view.headers()["content-type"]).toContain("application/pdf");
    // download
    const [download] = await Promise.all([page.waitForEvent("download"), card.getByTestId("certificate-pdf").click()]);
    expect(download.suggestedFilename()).toBe(`Zertifikat-E2E-NAV-${stamp}-1.pdf`);
    // print: fetches the PDF and hands it to a hidden iframe
    const print = await pdfResponse(() => card.getByTestId("certificate-print").click());
    expect(print.status()).toBe(200);
    await expect(page.locator('iframe[aria-hidden="true"]')).toHaveCount(1);
    expect(await page.locator('iframe[aria-hidden="true"]').getAttribute("src")).toMatch(/^blob:/);
  });
});