import { expect, test, type Page } from "@playwright/test";

import { createStudent, loginViaForm, mockAdvertisements, PASSWORD, useLanguage } from "./helpers";

// Dashboard order (2026-11-15): welcome → compact Werbung banner → hub with the main cards → Lernwerkzeuge → compact Lernserie;
// the A1–C1 levels are no longer separate buttons here (they live behind "A1–C1 Kurse"); no Erfolge / Zertifikate cards.
// 2026-11-29 (owner): the quick buttons "Mein Lehrer/in" (My Teacher), "Online Kurslar" and "Wörterbuch / Lug'at" sit directly under the
// Werbung banner (the hub stays one row of five on xl); the Wörterbuch is no longer a card of the Lernwerkzeuge row.
// 2026-12-29 (owner): the banner exists only while an advertisement is active.
// Checked at the brief's viewports. Local stack only.

test.use({ serviceWorkers: "block" }); // the PWA worker would answer before page.route()

async function login(page: Page, ads?: unknown[]) {
  await mockAdvertisements(page, ads);
  const email = await createStudent();
  await useLanguage(page, "de");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
}

const top = async (page: Page, id: string) => (await page.getByTestId(id).first().boundingBox())!.y;
const CARDS = ["courses", "purchase", "online-courses", "ebooks", "dictionary", "media", "prep", "ai-teacher", "ask-teacher", "games", "multilevel", "medals"];

test("order, compact banner, twelve equal hub cards (no level buttons, no wallet card), links, stats", async ({ page, isMobile }) => {
  await login(page);
  const hub = page.getByTestId("dashboard-hub");
  await expect(hub.getByTestId("hub-card")).toHaveCount(CARDS.length);
  expect(await hub.getByTestId("hub-card").evaluateAll((els) => els.map((e) => e.getAttribute("data-card")))).toEqual(CARDS);

  const order = ["dashboard-welcome", "dashboard-ad", "dashboard-hub", "dashboard-stats"];
  const ys = [];
  for (const id of order) ys.push(await top(page, id));
  expect(ys).toEqual([...ys].sort((a, b) => a - b));
  await expect(page.getByTestId("dashboard-achievements")).toHaveCount(0);
  await expect(page.getByTestId("dashboard-wallet")).toHaveCount(0);
  await expect(page.getByTestId("dashboard-quick-links")).toHaveCount(0);
  await expect(page.getByTestId("dashboard-learning-tools")).toHaveCount(0);
  await expect(hub.getByTestId("hub-art")).toHaveCount(CARDS.length);
  await expect(page.getByTestId("dashboard-certificates")).toHaveCount(0);
  // the old per-level frame is gone: no A1/A2/B1/B2/C1 buttons on the dashboard
  await expect(page.getByTestId("dashboard-courses")).toHaveCount(0);
  await expect(page.getByTestId("dashboard-course")).toHaveCount(0);
  for (const level of ["A1", "A2", "B1", "B2", "C1"]) await expect(page.locator(`main [data-level="${level}"]`)).toHaveCount(0);

  // compact banner: one link with a CTA; 150–190 px high from 640 px on, phone well under half the screen
  const ad = page.getByTestId("dashboard-ad").locator("a").first();
  await expect(ad).toBeVisible();
  expect(await ad.getAttribute("href")).toBeTruthy();
  const adBox = (await ad.boundingBox())!;
  if (isMobile) expect(adBox.height).toBeLessThan(page.viewportSize()!.height * 0.45);
  else expect(adBox.height).toBeLessThanOrEqual(191);

  // hub: names, descriptions and targets (German)
  const card = (id: string) => hub.locator(`[data-card="${id}"]`);
  await expect(card("courses")).toContainText("A1–C1 Kurse");
  await expect(card("media")).toContainText("Medien");
  await expect(card("media")).toContainText("Bibliothek, Musik und Filme entdecken");
  await expect(card("prep")).toContainText("Vorbereitung");
  await expect(card("medals")).toContainText("Medaillen");
  await expect(card("medals")).toContainText("Deine Medaillen und Erfolge ansehen");
  await expect(card("purchase")).toContainText("Kauf-Center");
  for (const [id, href] of [["courses", "/kurse"], ["media", "/medien"], ["prep", "/vorbereitung"], ["medals", "/achievements"], ["purchase", "/purchases"]]) {
    await expect(card(id)).toHaveAttribute("href", href);
  }
  // the new cards: names (German), texts and targets
  await expect(card("online-courses")).toContainText("Online-Kurse");
  await expect(card("ebooks")).toContainText("E-Books"); // took the place of "Mein Lehrer/in" (2026-12-23)
  await expect(card("dictionary")).toContainText("Wörterbuch");
  await expect(card("ai-teacher")).toContainText("KI-Lehrer");
  await expect(card("ask-teacher")).toContainText("Frag deinen Lehrer");
  await expect(card("games")).toContainText("Spiele");
  await expect(card("multilevel")).toContainText("Stufe Bestimmung");
  for (const [id, href] of [["online-courses", "/online-kurse"], ["ebooks", "/e-books"], ["dictionary", "/woerterbuch"], ["ai-teacher", "/ai-teacher"], ["ask-teacher", "/ustozga-savol"], ["games", "/spiele"], ["multilevel", "/vizu-multilevel"]]) {
    await expect(card(id)).toHaveAttribute("href", href);
  }
  // owner 2026-12-23: all cards are exactly the same size (polled: the cards slide in with a staggered entrance animation first)
  await page.mouse.move(2, 2); // the login click leaves the pointer somewhere: a hovered card is lifted by 4 px
  await expect.poll(async () => new Set(await hub.getByTestId("hub-card").evaluateAll((els) => els.map((e) => { const r = e.getBoundingClientRect(); return `${Math.round(r.width)}x${Math.round(r.height)}`; }))).size, { timeout: 5_000 }).toBe(1);
  if (!isMobile && page.viewportSize()!.width >= 1280) {
    // whole rows: 12 cards in 3 rows of four, or 2 rows of six on a very wide screen
    await expect.poll(async () => new Set(await hub.getByTestId("hub-card").evaluateAll((els) => els.map((e) => Math.round(e.getBoundingClientRect().top)))).size, { timeout: 5_000 }).toBeLessThanOrEqual(3);
  }
  if (!isMobile) {
    const welcome = (await page.getByTestId("dashboard-welcome").boundingBox())!;
    expect(welcome.height).toBeLessThan(90);
  }
  await card("ebooks").click();
  await expect(page).toHaveURL(/\/e-books$/);
  await page.goto("/dashboard");
  await card("dictionary").click();
  await expect(page).toHaveURL(/\/woerterbuch$/);
  await page.goto("/dashboard");

  // old course links keep working
  await page.goto("/kurse/a1");
  await expect(page).toHaveURL(/\/kurse$/); // the level page redirects to the Mein Weg map
  await page.goto("/dashboard");

  // compact Lernserie: four facts
  const stats = page.getByTestId("dashboard-streak");
  await expect(stats).toContainText("Aktuelle Serie");
  await expect(stats).toContainText("Lerntage (letzte 7 Tage)");
  await expect(stats).toContainText("Lernzeit gesamt");
  await expect(stats).toContainText("Letzte Aktivität");
  expect((await stats.boundingBox())!.height).toBeLessThan(isMobile ? 220 : 140);
});

// 2026-11-29: the main part of the dashboard fits one desktop screen at 100 %, the whole width is used when zoomed far out (a very
// wide viewport), and every button is 44 px
for (const [width, height] of [[1920, 1080], [1919, 868], [1366, 768], [3838, 1736]] as const) {
  test(`one screen, full width, one button height at ${width}×${height}`, async ({ page, isMobile }) => {
    test.skip(isMobile, "viewport sweep runs once (desktop project)");
    await page.setViewportSize({ width, height });
    await login(page);
    await expect(page.getByTestId("hub-card")).toHaveCount(CARDS.length);
    // welcome, banner and the first row of cards are on the first screen (polled: entrance animations)
    await expect.poll(async () => { const b = (await page.getByTestId("hub-card").first().boundingBox())!; return b.y + b.height; }).toBeLessThanOrEqual(height);
    // the sidebar settles to its width first (it is animated)
    const asideWidth = async () => Math.round((await page.locator("aside").first().boundingBox())!.width);
    await expect.poll(asideWidth).toBe(252);
    const main = (await page.locator("main").boundingBox())!;
    for (const id of ["dashboard-hub", "dashboard-stats"]) {
      expect((await page.getByTestId(id).boundingBox())!.width, `${id} uses the width`).toBeGreaterThan(main.width - 40);
    }
    expect((await page.locator("header").first().boundingBox())!.height).toBeLessThanOrEqual(68);
    const heights = await page.locator('main [data-ui="button"], header button')
      .evaluateAll((els) => [...new Set(els.map((e) => (e as HTMLElement).offsetHeight).filter(Boolean))]);
    expect(heights).toEqual([44]);
  });
}

test("without an active advertisement there is no banner: only the penguin, above the cards", async ({ page }) => {
  await login(page, []);
  await expect(page.getByTestId("dashboard-hub")).toBeVisible();
  await expect(page.getByTestId("dashboard-ad")).toHaveCount(0);
  const stage = page.getByTestId("dashboard-penguin-stage");
  await expect(stage.getByTestId("new-year-penguin")).toBeAttached({ timeout: 8_000 });
  await expect(stage.locator("a")).toHaveCount(0);
  // the stage takes no height of its own: the cards begin at the line the penguin rises from (polled: entrance animations)
  await expect.poll(async () => Math.abs((await top(page, "dashboard-penguin-stage")) - (await top(page, "dashboard-hub")))).toBeLessThanOrEqual(2);
  expect((await stage.boundingBox())?.height ?? 0).toBe(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
});

test.describe("banner picture", () => {
  // 2026-11-29: one picture, shown whole and in its own proportions on every screen; across the banner on a phone, as high as the
  // low banner (150–190 px) from 640 px on, with the button always beside or under it
  for (const [shape, w, h] of [["wide", 1600, 600], ["landscape", 1280, 720], ["tall", 800, 1000]] as const) {
    test(`${shape} banner picture fits the screen without cropping`, async ({ page, isMobile }) => {
      test.skip(isMobile, "viewport sweep runs once (desktop project)");
      await page.route("https://banner.test/**", (r) => r.fulfill({ contentType: "image/svg+xml",
        body: `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="#1d4ed8"/><rect x="8" y="8" width="${w - 16}" height="${h - 16}" fill="none" stroke="#f59e0b" stroke-width="16"/></svg>` }));
      await login(page, [{ id: "00000000-0000-0000-0000-000000000001", title: "Yangi kurs", description: "Qisqa tavsif",
        image_url: "https://banner.test/p.svg", cta_text: "Batafsil", click_path: "/x", link_type: "INTERNAL", internal_path: "/kurse" }]);
      const widths: number[] = [];
      for (const [vw, vh] of [[360, 800], [820, 1180], [1366, 768], [1920, 1080]]) {
        await page.setViewportSize({ width: vw, height: vh });
        const img = page.getByTestId("dashboard-ad").locator("img").first();
        await expect.poll(() => img.evaluate((i: HTMLImageElement) => i.complete && i.naturalWidth > 0)).toBe(true);
        await page.waitForTimeout(500);
        const m = await img.evaluate((i: HTMLImageElement) => {
          const box = i.getBoundingClientRect(), banner = i.closest("a")!.getBoundingClientRect();
          const cta = i.closest("a")!.querySelector('[data-ui="button"]')!.getBoundingClientRect();
          return { fit: getComputedStyle(i).objectFit, w: box.width, h: box.height, ratio: i.naturalWidth / i.naturalHeight, banner: banner.width, bannerHeight: banner.height,
            inside: box.left >= banner.left - 1 && box.right <= banner.right + 1 && box.bottom <= banner.bottom + 1,
            cta: { h: cta.height, inside: cta.left >= banner.left && cta.right <= banner.right && cta.top >= banner.top && cta.bottom <= banner.bottom },
            apart: cta.left >= box.right - 1 || cta.top >= box.bottom - 1 };
        });
        expect(m.fit).toBe("contain"); // never cropped or stretched
        expect(m.inside).toBe(true);
        expect(m.cta.inside, `button inside the banner @${vw}`).toBe(true);
        expect(m.cta.h).toBeGreaterThanOrEqual(44);
        expect(m.apart, `button never over the picture @${vw}`).toBe(true);
        const shown = Math.min(m.w, m.h * m.ratio); // the picture as painted inside its box
        widths.push(shown);
        if (vw === 360 && shape !== "tall") expect(shown).toBeGreaterThan(m.banner - 4); // phone: the whole banner width
        if (vw >= 640) {
          expect(m.bannerHeight).toBeGreaterThanOrEqual(149);
          expect(m.bannerHeight).toBeLessThanOrEqual(191);
          expect(m.w).toBeLessThanOrEqual(m.banner * 0.45 + 1);
        }
        expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
        if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/banner-${shape}-${vw}.png` });
      }
      expect(widths[3]).toBeGreaterThanOrEqual(widths[2]); // a taller screen gets the taller banner
    });
  }
});

for (const vp of [
  { width: 1920, height: 1080 }, { width: 1440, height: 900 }, { width: 1366, height: 768 },
  { width: 820, height: 1180 }, { width: 390, height: 844 }, { width: 360, height: 800 },
]) {
  test(`no horizontal overflow and banner on top at ${vp.width}×${vp.height}`, async ({ page, isMobile }) => {
    test.skip(isMobile, "viewport sweep runs once (desktop project)");
    await page.setViewportSize(vp);
    await login(page);
    await expect(page.getByTestId("hub-card")).toHaveCount(CARDS.length);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);
    expect(await top(page, "dashboard-ad")).toBeLessThan(vp.height); // banner visible on arrival
    expect(await top(page, "dashboard-ad")).toBeLessThan(await top(page, "dashboard-hub"));
    expect(await top(page, "dashboard-hub")).toBeLessThan(await top(page, "dashboard-stats"));
    // every hub card is easy to tap and none is clipped
    for (const box of await page.getByTestId("hub-card").evaluateAll((els) => els.map((e) => ({ h: e.getBoundingClientRect().height, clipped: e.scrollWidth > e.clientWidth + 1 })))) {
      expect(box.h).toBeGreaterThanOrEqual(44);
      expect(box.clipped).toBe(false);
    }
    // no clipped button text on any card
    for (const id of CARDS) {
      const clipped = await page.locator(`[data-testid="hub-card"][data-card="${id}"]`).locator('[data-ui="button"]').evaluate((el) => el.scrollWidth > el.clientWidth + 1);
      expect(clipped, `${id} text clipped`).toBe(false);
    }
    const adBox = (await page.getByTestId("dashboard-ad").boundingBox())!;
    expect(adBox.height).toBeLessThanOrEqual(191);
    if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/dashboard-${vp.width}.png`, fullPage: true });
  });
}