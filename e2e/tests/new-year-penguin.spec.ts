import { expect, test, type Page } from "@playwright/test";

import { loginViaForm, mockAdvertisements, PASSWORD, useLanguage } from "./helpers";

// New Year penguin behind the dashboard Werbung banner (local stack only).
const SHOTS = process.env.PENGUIN_SHOTS; // optional folder for screenshots

test.use({ serviceWorkers: "block" }); // the PWA worker would answer before page.route()

async function openDashboard(page: Page) {
  await mockAdvertisements(page);
  await useLanguage(page, "uz");
  await loginViaForm(page, "gc-student1@example.com", PASSWORD);
  await page.waitForURL(/\/dashboard/);
  await expect(page.getByTestId("dashboard-ad")).toBeVisible();
}

test.describe("New Year penguin", () => {
  test("rises from behind the banner, shows the promo line, loops, banner stays in front", async ({ page }, info) => {
    await openDashboard(page);
    const penguin = page.getByTestId("new-year-penguin");
    const text = page.getByTestId("new-year-penguin-text");
    await expect(penguin).toBeAttached({ timeout: 8000 });

    // fully transparent: no layer of the overlay paints a background
    const backgrounds = await page.evaluate(() => {
      const root = document.querySelector('[data-testid="new-year-penguin"]') as HTMLElement;
      const els = [root, ...Array.from(root.querySelectorAll("div, svg"))] as HTMLElement[];
      return els.map((e) => getComputedStyle(e).backgroundColor);
    });
    expect(backgrounds.every((c) => c === "rgba(0, 0, 0, 0)" || c === "transparent")).toBe(true);

    // the banner wrapper sits above the overlay (z-order)
    const z = await page.evaluate(() => {
      const root = document.querySelector('[data-testid="new-year-penguin"]') as HTMLElement;
      const banner = root.nextElementSibling as HTMLElement;
      return { overlay: getComputedStyle(root).zIndex, banner: getComputedStyle(banner).zIndex, pe: getComputedStyle(root).pointerEvents };
    });
    expect(z).toEqual({ overlay: "0", banner: "10", pe: "none" });

    // presentation phase: the line is visible (HTML text) except on phones, the penguin sticks out above the banner
    await expect.poll(async () => Number(await text.evaluate((e) => getComputedStyle(e).opacity)), { timeout: 15000 }).toBeGreaterThan(0.95);
    const geo = await page.evaluate(() => {
      const rise = document.querySelector('[data-testid="new-year-penguin"] svg')!.getBoundingClientRect();
      const ad = document.querySelector('[data-testid="dashboard-ad"]')!.getBoundingClientRect();
      return { svgTop: rise.top, adTop: ad.top, svgW: rise.width };
    });
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/${info.project.name}-present.png` });
    expect(geo.svgTop).toBeLessThan(geo.adTop - 40); // clearly above the banner edge (risen)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);

    // nothing of the overlay covers the welcome text, and the promo line stays beside the penguin inside the viewport
    const overlap = await page.evaluate(() => {
      const hit = (a: DOMRect, b: DOMRect) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
      const welcome = Array.from(document.querySelectorAll('[data-testid="dashboard-welcome"] h1, [data-testid="dashboard-welcome"] p')).map((e) => e.getBoundingClientRect());
      const pill = document.querySelector('[data-testid="new-year-penguin-text"]')!.getBoundingClientRect();
      const svg = document.querySelector('[data-testid="new-year-penguin"] svg')!.getBoundingClientRect();
      return {
        covers: welcome.some((w) => hit(w, pill) || hit(w, svg)),
        pillInside: pill.left >= 0 && svg.right <= window.innerWidth,
        pillBesidePenguin: pill.right <= svg.left + svg.width * 0.2,
      };
    });
    expect(overlap).toEqual({ covers: false, pillInside: true, pillBesidePenguin: true });

    // the point just inside the banner's top edge belongs to the banner, never to the penguin
    const hit = await page.evaluate(() => {
      const ad = document.querySelector('[data-testid="dashboard-ad"]')!.getBoundingClientRect();
      const svg = document.querySelector('[data-testid="new-year-penguin"] svg')!.getBoundingClientRect();
      const el = document.elementFromPoint(svg.left + svg.width / 2, ad.top + 12)!;
      return !!el.closest('[data-testid="dashboard-ad"]');
    });
    expect(hit).toBe(true);

    // hidden phase: only the hat tip is left (<= 14 px above the banner), the line is gone; then it comes back (loop)
    await expect.poll(async () => page.evaluate(() => {
      const svg = document.querySelector('[data-testid="new-year-penguin"] svg')!.getBoundingClientRect();
      const ad = document.querySelector('[data-testid="dashboard-ad"]')!.getBoundingClientRect();
      return (ad.top - svg.top) / svg.height;
    }), { timeout: 15000 }).toBeLessThan(0.2);
    // lift ratio ~0.09 = only the hat tip is above the banner (risen: ~0.82)
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/${info.project.name}-hidden.png` });
    await expect.poll(async () => page.evaluate(() => {
      const svg = document.querySelector('[data-testid="new-year-penguin"] svg')!.getBoundingClientRect();
      const ad = document.querySelector('[data-testid="dashboard-ad"]')!.getBoundingClientRect();
      return (ad.top - svg.top) / svg.height;
    }), { timeout: 15000 }).toBeGreaterThan(0.7);
  });

  test("prefers-reduced-motion: still penguin, no animation", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openDashboard(page);
    await expect(page.getByTestId("new-year-penguin")).toBeAttached({ timeout: 8000 });
    const names = await page.evaluate(() => {
      const root = document.querySelector('[data-testid="new-year-penguin"]')!;
      return Array.from(root.querySelectorAll("*")).map((e) => getComputedStyle(e).animationName).filter((n) => n !== "none");
    });
    expect(names).toEqual([]);
  });
});
