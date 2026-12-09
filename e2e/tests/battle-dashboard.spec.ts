import { execFileSync } from "node:child_process";
import { deflateSync } from "node:zlib";

import { expect, test, type Page } from "@playwright/test";

import { createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Battle on the dashboard, open access, custom icon, profile photo (upload / crop / replace / remove) and the
// photo on Battle screens. Local stack only; `psql` is used to give one test user a premium period.

const PSQL = process.env.E2E_PSQL ?? "C:/Program Files/PostgreSQL/18/bin/psql.exe";
const DB = process.env.E2E_DB ?? "vizu_gcr_e2e";

function sql(q: string) {
  return execFileSync(PSQL, ["-h", "127.0.0.1", "-p", "54329", "-U", "postgres", "-d", DB, "-tAc", q], { encoding: "utf8" }).trim();
}

const CRC = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});
function crc32(buf: Buffer) {
  let c = 0xffffffff;
  for (const b of buf) c = CRC[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
/** A real RGB PNG (two colour halves) without any image library. */
function png(w: number, h: number): Buffer {
  const chunk = (type: string, data: Buffer) => {
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length);
    const td = Buffer.concat([Buffer.from(type), data]);
    const crc = Buffer.alloc(4);
    crc.writeUInt32BE(crc32(td));
    return Buffer.concat([len, td, crc]);
  };
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0);
  ihdr.writeUInt32BE(h, 4);
  ihdr.set([8, 2, 0, 0, 0], 8);
  const rows = [];
  for (let y = 0; y < h; y++) {
    const row = Buffer.alloc(1 + w * 3);
    for (let x = 0; x < w; x++) row.set(x < w / 2 ? [57, 132, 232] : [242, 196, 91], 1 + x * 3);
    rows.push(row);
  }
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", deflateSync(Buffer.concat(rows))), chunk("IEND", Buffer.alloc(0))]);
}

async function login(page: Page) {
  const email = await createStudent();
  await useLanguage(page, "de");
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
  return email;
}

test("anonymous visitors are sent to the login page", async ({ page }) => {
  await page.goto("/battle");
  await expect(page).toHaveURL(/\/login/, { timeout: 15_000 });
});

test("dashboard: O'yinlar tile instead of the Battle banner, no 'Lernwerkzeuge' heading, Battle inside the games hub", async ({ page, isMobile }) => {
  await login(page);
  const games = page.getByTestId("dashboard-games-tile");
  const tools = page.getByTestId("dashboard-learning-tools");
  await expect(games).toBeVisible();
  await expect(games).toHaveAttribute("href", "/spiele");
  await expect(games).toContainText("Spiele");
  // 2026-12-06 (owner): the Battle banner and the "Lernwerkzeuge / O'quv vositalari" heading are gone from the dashboard
  await expect(page.getByTestId("dashboard-battle-banner")).toHaveCount(0);
  await expect(page.getByText("Lernwerkzeuge")).toHaveCount(0);
  await expect(tools.getByRole("link", { name: "Stufe Bestimmung öffnen" })).toBeVisible();
  // 2026-12-09 (owner): VIZU-Dialogen tile next to them
  const dialogen = page.getByTestId("dashboard-dialog-tile");
  await expect(dialogen).toBeVisible();
  await expect(dialogen).toHaveAttribute("href", "/dialog");
  await expect(dialogen).toContainText("VIZU-Dialogen");
  // the Wörterbuch is a quick button under the Werbung banner (no second link in the tools row)
  await expect(tools.locator('a[href="/woerterbuch"]')).toHaveCount(0);
  await expect(page.locator('[data-testid="quick-link"][data-link="dictionary"]')).toHaveAttribute("href", "/woerterbuch");
  // Vorbereitung and the A1–C1 courses are cards of the dashboard hub now (one navigation, no duplicates in the tools row)
  await expect(tools.getByRole("link", { name: "Zertifikatsprüfungen öffnen" })).toHaveCount(0);
  await expect(page.getByTestId("dashboard-hub").locator('[data-card="prep"]')).toHaveAttribute("href", "/vorbereitung");
  await expect(page.getByTestId("dashboard-hub").getByRole("heading", { name: "A1–C1 Kurse" })).toBeVisible();
  await expect(page.getByTestId("hub-card")).toHaveCount(5);
  await expect(page.getByTestId("dashboard-stats")).toBeVisible();
  await expect(page.getByTestId("dashboard-achievements")).toHaveCount(0);
  await expect(page.getByTestId("dashboard-certificates")).toHaveCount(0);

  await tools.getByRole("link", { name: "Stufe Bestimmung öffnen" }).click();
  await expect(page).toHaveURL(/\/vizu-multilevel$/);
  await expect(page.getByRole("heading", { name: "Stufe Bestimmung" })).toBeVisible();
  await expect(page.getByText("Bestimme dein aktuelles Deutschniveau.")).toBeVisible();
  await page.goto("/dashboard");
  await page.locator('[data-testid="quick-link"][data-link="dictionary"]').click();
  await expect(page).toHaveURL(/\/woerterbuch$/);
  await page.goto("/dashboard");

  const gamesBox = await games.boundingBox();
  const hubBox = await page.getByTestId("dashboard-hub").boundingBox();
  expect(hubBox!.y).toBeLessThan(gamesBox!.y); // the five main cards come first, the O'yinlar tile follows directly below
  // starts on the first screen (above it: the compact Werbung banner and, since 2026-11-29, the quick buttons under it)
  if (!isMobile) expect(gamesBox!.y).toBeLessThan(page.viewportSize()!.height);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
  // since 2026-12-06 Battle lives inside the games hub: the sidebar has one "Spiele" entry (/spiele), Battle itself is a card there
  if (!isMobile) {
    await expect(page.locator('aside a[href="/spiele"]')).toHaveCount(1);
    await expect(page.locator('aside a[href="/battle"]')).toHaveCount(0);
  }

  await games.click();
  await expect(page).toHaveURL(/\/spiele$/);
  await page.goto("/battle");
  await expect(page).toHaveURL(/\/battle$/);
  await expect(page.getByTestId("battle-home")).toBeVisible({ timeout: 15_000 });
  await expect(page.getByTestId("battle-nav").locator('svg[data-icon="battle"]').first()).toBeVisible();
  await expect(page.locator('link[rel="icon"][href*="battle-icon.svg"]')).toHaveCount(1);
});

test("a student with a premium period plays exactly like everybody else", async ({ page }) => {
  const email = await login(page);
  sql(`UPDATE users SET premium_until = now() + interval '30 days' WHERE email = '${email}'`);
  await page.goto("/battle");
  await expect(page.getByTestId("battle-start")).toBeEnabled({ timeout: 15_000 });
  await page.getByTestId("battle-practice").click();
  await expect(page.getByTestId("battle-countdown").or(page.getByTestId("battle-arena"))).toBeVisible({ timeout: 15_000 });
});

test("profile photo: crop + upload, shown in Battle and leaderboard, wrong file rejected, replace, remove", async ({ page }) => {
  test.setTimeout(90_000);
  await login(page);
  await page.goto("/settings");
  await page.getByTestId("profile-photo-input").setInputFiles({ name: "ich.png", mimeType: "image/png", buffer: png(400, 300) });
  await expect(page.getByTestId("photo-cropper")).toBeVisible();
  await page.getByTestId("photo-crop-zoom").fill("2");
  const uploaded = page.waitForResponse((r) => r.url().includes("/users/me/photo") && r.request().method() === "POST");
  await page.getByTestId("profile-photo-save").click();
  const res = await uploaded;
  expect(res.status()).toBe(200);
  expect((await res.json()).profile_image).toMatch(/^\/uploads\/avatars\/[0-9a-f]{32}\.webp$/);
  const card = page.getByTestId("profile-photo-card");
  await expect(card.getByTestId("profile-photo-remove")).toBeVisible({ timeout: 15_000 });

  // a text file that claims to be a PNG passes the browser check but not the server's
  await page.getByTestId("profile-photo-input").setInputFiles({ name: "fake.png", mimeType: "image/png", buffer: Buffer.from("<svg onload=alert(1)>not an image") });
  await page.getByTestId("profile-photo-save").click();
  await expect(page.getByTestId("profile-photo-error")).toContainText("kein gültiges Bild");
  await page.getByRole("button", { name: "Abbrechen" }).click();

  await page.goto("/battle");
  await expect(page.getByTestId("battle-home").getByTestId("player-photo").first()).toBeVisible({ timeout: 15_000 });
  await expect(page.getByTestId("battle-nav").getByTestId("player-photo")).toBeVisible();
  await page.goto("/battle/rangliste");
  await expect(page.getByTestId("battle-leaderboard").getByTestId("player-photo").first()).toBeVisible({ timeout: 15_000 });

  // replace from inside Battle, then remove → the 3D avatar comes back
  await page.goto("/battle?avatar=1");
  await page.getByTestId("battle-photo-input").setInputFiles({ name: "neu.png", mimeType: "image/png", buffer: png(300, 300) });
  await page.getByTestId("battle-photo-save").click();
  await expect(page.getByTestId("battle-photo-remove")).toBeVisible({ timeout: 15_000 });
  await page.getByTestId("battle-photo-remove").click();
  await expect(page.getByTestId("battle-photo-pick")).toHaveText(/Hochladen/, { timeout: 15_000 });
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("battle-home").getByTestId("player-photo")).toHaveCount(0);
});

// 2026-12-09 (owner): "Stufe Bestimmung" is "Daraja Aniqlash" in Uzbek mode (German mode keeps the German name)
test("dashboard tile: Daraja Aniqlash in Uzbek, Stufe Bestimmung in German", async ({ page }) => {
  await login(page);
  const tile = page.getByTestId("dashboard-multilevel-tile");
  await expect(tile).toContainText("Stufe Bestimmung");
  await expect(tile).toHaveAttribute("aria-label", "Stufe Bestimmung öffnen");
  await page.addInitScript(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 }))); // runs after the helper's "de"
  await page.reload();
  await expect(page.getByTestId("dashboard-multilevel-tile")).toContainText("Daraja Aniqlash");
  await expect(page.getByTestId("dashboard-multilevel-tile")).toHaveAttribute("aria-label", "Daraja Aniqlash sahifasini ochish");
  await expect(page.getByTestId("dashboard-learning-tools")).not.toContainText("Stufe Bestimmung");
  await page.getByTestId("dashboard-multilevel-tile").click();
  await expect(page).toHaveURL(/\/vizu-multilevel$/);
  await expect(page.getByRole("heading", { name: "Daraja Aniqlash" })).toBeVisible();
});