import { devices, expect, test, type Browser, type BrowserContext, type Page } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// VIZU Dame (online checkers) on the local stack: the backend needs the checkers migration (d7a3c5e9b1f2) on the E2E database.
// Two independent, authenticated browser contexts play each other (own cookies / storage), the server is the only judge.

const API = `${API_URL}/api/v1/games/checkers`;

const ADMIN_API = `${API_URL}/api/v1/admin/games/checkers`;

async function call(method: string, path: string, token: string, body?: unknown, base = API) {
  const res = await fetch(`${base}${path}`, {
    method, headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined,
  });
  return { status: res.status, json: await res.json().catch(() => null) };
}

interface Player { email: string; token: string; page: Page; ctx: BrowserContext }

async function player(browser: Browser, options: Parameters<Browser["newContext"]>[0] = { viewport: { width: 1366, height: 800 } }): Promise<Player> {
  const ctx = await browser.newContext(options);
  const page = await ctx.newPage();
  await useLanguage(page, "de");
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
  return { email, token: await apiToken(email, PASSWORD), page, ctx };
}

async function noHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow, "horizontal scroll").toBeLessThanOrEqual(1);
}

/** Both players press "Gegner suchen"; resolves with the match page of each (same match id). */
async function quickMatch(a: Player, b: Player) {
  await a.page.goto("/spiele/dame");
  await b.page.goto("/spiele/dame");
  await a.page.getByTestId("queue-start").click();
  await expect(a.page.getByTestId("queue-searching")).toBeVisible();
  await b.page.getByTestId("queue-start").click();
  await expect(a.page).toHaveURL(/\/spiele\/dame\/match\//, { timeout: 20_000 });
  await expect(b.page).toHaveURL(/\/spiele\/dame\/match\//, { timeout: 20_000 });
  const id = a.page.url().split("/").pop()!;
  expect(b.page.url().split("/").pop()).toBe(id);
  for (const p of [a, b]) await expect(p.page.getByTestId("checkers-board")).toBeVisible({ timeout: 15_000 });
  const colorA = await a.page.getByTestId("checkers-board").getAttribute("data-my-color");
  const white = colorA === "w" ? a : b;
  const black = white === a ? b : a;
  return { id, white, black };
}

async function tapSquare(p: Player, n: number, touch: boolean) {
  const sq = p.page.getByTestId(`sq-${n}`);
  if (touch) await sq.tap();
  else await sq.click();
}

async function apiMove(p: Player, id: string) {
  const s = await call("GET", `/matches/${id}`, p.token);
  expect(s.status).toBe(200);
  expect(s.json.legal.length).toBeGreaterThan(0);
  const r = await call("POST", `/matches/${id}/move`, p.token, { ply: s.json.ply, path: s.json.legal[0].path });
  expect(r.status, JSON.stringify(r.json)).toBe(200);
}

test.describe("Spiele — student pages", () => {
  test("sidebar entry, hub with Battle + Dame cards, lobby and leaderboard", async ({ page }) => {
    await useLanguage(page, "de");
    await loginViaForm(page, await createStudent(), PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
    await page.goto("/spiele");
    await expect(page.getByTestId("games-hub")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("games-title")).toHaveText("Spiele");
    await expect(page.getByTestId("game-card")).toHaveCount(2);
    for (const game of ["battle", "dame"]) {
      const card = page.locator(`[data-testid="game-card"][data-game="${game}"]`);
      await expect(card.getByTestId("game-difficulty")).toBeVisible();
      await expect(card.getByTestId("game-best")).toBeVisible();
      await expect(card.getByTestId("game-rating")).toBeVisible();
      await expect(page.getByTestId(`play-${game}`)).toBeVisible();
    }
    await noHorizontalScroll(page);

    await page.getByTestId("play-dame").click();
    await expect(page.getByTestId("checkers-lobby")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("stats-rating")).toHaveText("1000");
    await expect(page.getByTestId("stats-rank")).toHaveText("Amateur");
    await expect(page.getByTestId("quick-match")).toBeVisible();
    await expect(page.getByTestId("friend-room")).toBeVisible();
    await noHorizontalScroll(page);

    await page.goto("/spiele/dame/rangliste");
    await expect(page.getByTestId("checkers-leaderboard")).toBeVisible({ timeout: 20_000 });
    for (const p of ["all", "week", "month"]) {
      await page.getByTestId(`lb-tab-${p}`).click();
      await expect(page.getByTestId("lb-me")).toBeVisible();
    }
    await noHorizontalScroll(page);

    // Battle moved into the hub: its page still works and shows the 500-point level panel
    await page.goto("/battle");
    await expect(page.getByTestId("battle-level")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("level-code")).toHaveText("A1");
    await expect(page.getByTestId("level-label")).toHaveText("Anfänger");
    await expect(page.getByTestId("level-needed")).toContainText("A2");
    await expect(page.getByTestId("level-next")).toContainText("Grundstufe");
    await noHorizontalScroll(page);

    // Battle leaderboard: Top 100 with all-time / weekly / monthly tabs
    await page.goto("/battle/rangliste");
    await expect(page.getByTestId("leaderboard-top")).toHaveText("Top 100", { timeout: 20_000 });
    for (const p of ["week", "month", "all"]) {
      await page.getByTestId(`leaderboard-period-${p}`).click();
      await expect(page.getByTestId(`leaderboard-period-${p}`)).toHaveAttribute("aria-selected", "true");
      await expect(page.getByTestId("leaderboard-me")).toBeVisible({ timeout: 10_000 });
    }
    await noHorizontalScroll(page);
  });

  test("the sidebar shows Spiele instead of Battle", async ({ page, isMobile }) => {
    test.skip(isMobile, "desktop sidebar");
    await useLanguage(page, "de");
    await loginViaForm(page, await createStudent(), PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
    const nav = page.locator("aside nav, nav").filter({ has: page.locator('a[href="/spiele"]') }).first();
    await expect(nav.locator('a[href="/spiele"]')).toBeVisible();
    await expect(nav.locator('a[href="/battle"]')).toHaveCount(0);
  });

  test("protected: logged out visitors are sent to the login", async ({ page }) => {
    await page.goto("/spiele/dame");
    await expect(page).toHaveURL(/\/login/, { timeout: 20_000 });
  });
});

test.describe("VIZU Dame — two independent players", () => {
  test.skip(({ isMobile }) => isMobile, "two desktop browser contexts; the phone viewport has its own test below");

  test("quick match → moves with one word card per move → rated result exactly once → leaderboard and replay", async ({ browser }) => {
    test.setTimeout(240_000);
    const a = await player(browser);
    const b = await player(browser);
    try {
      const { id, white, black } = await quickMatch(a, b);
      const boardW = white.page.getByTestId("checkers-board");
      const boardB = black.page.getByTestId("checkers-board");
      await expect(boardW).toHaveAttribute("data-ply", "0");
      await expect(white.page.getByTestId("turn-banner")).toHaveAttribute("data-my-turn", "1");
      await expect(black.page.getByTestId("turn-banner")).toHaveAttribute("data-my-turn", "0");
      await expect(white.page.getByTestId("my-bar-name")).toHaveText("Du");
      await noHorizontalScroll(white.page);

      // the opponent cannot move out of turn (UI) and the server refuses it too
      await expect(black.page.getByTestId("sq-20")).toBeDisabled();
      const early = await call("POST", `/matches/${id}/move`, black.token, { ply: 0, path: [19, 23] });
      expect(early.status).toBe(409);

      // an illegal move by the right player is refused and changes nothing
      const illegal = await call("POST", `/matches/${id}/move`, white.token, { ply: 0, path: [30, 12] });
      expect(illegal.status).toBe(422);
      await expect(boardW).toHaveAttribute("data-ply", "0");

      // White plays 31-27 with the mouse
      await tapSquare(white, 31, false);
      await expect(white.page.getByTestId("sq-31")).toHaveAttribute("data-selected", "1");
      await expect(white.page.getByTestId("sq-27")).toHaveAttribute("data-target", "1");
      await tapSquare(white, 27, false);
      await expect(boardW).toHaveAttribute("data-ply", "1");
      await expect(boardB).toHaveAttribute("data-ply", "1", { timeout: 10_000 });

      // exactly one card, the same word on both screens, gone after ~2.5 s
      const cardW = white.page.getByTestId("vocab-card");
      const cardB = black.page.getByTestId("vocab-card");
      await expect(cardW).toHaveCount(1);
      await expect(cardB).toHaveCount(1, { timeout: 5_000 });
      const first = await white.page.getByTestId("vocab-card-de").innerText();
      expect(await black.page.getByTestId("vocab-card-de").innerText()).toBe(first);
      expect((await white.page.getByTestId("vocab-card-uz").innerText()).length).toBeGreaterThan(0);
      // it never blocks the board: black can already move while the card is showing
      await expect(black.page.getByTestId("turn-banner")).toHaveAttribute("data-my-turn", "1");
      await expect(cardW).toHaveCount(0, { timeout: 6_000 });
      await expect(cardB).toHaveCount(0, { timeout: 6_000 });

      // Black answers 20-24 by touch-less click; second card is a different word
      await tapSquare(black, 20, false);
      await tapSquare(black, 24, false);
      await expect(boardB).toHaveAttribute("data-ply", "2");
      await expect(boardW).toHaveAttribute("data-ply", "2", { timeout: 10_000 });
      await expect(cardW).toHaveCount(1, { timeout: 5_000 });
      expect(await white.page.getByTestId("vocab-card-de").innerText()).not.toBe(first);
      await expect(cardW).toHaveCount(0, { timeout: 6_000 });

      // reconnect: a refresh shows the same game and no card for old moves
      await white.page.reload();
      await expect(boardW).toBeVisible({ timeout: 15_000 });
      await expect(boardW).toHaveAttribute("data-ply", "2");
      await expect(boardW).toHaveAttribute("data-my-color", "w"); // the same colour after a refresh
      await white.page.waitForTimeout(1500);
      await expect(cardW).toHaveCount(0);
      await expect(white.page.getByTestId("move-row")).toHaveCount(1);

      // play on until the game counts for the rating (6+ plies), through the API (legal moves chosen by the server's own list)
      for (let ply = 2; ply < 8; ply++) await apiMove(ply % 2 === 0 ? white : black, id);
      await expect(boardW).toHaveAttribute("data-ply", "8", { timeout: 10_000 });
      await expect(boardB).toHaveAttribute("data-ply", "8", { timeout: 10_000 });
      await expect(white.page.getByTestId("move-row")).toHaveCount(4);

      // draw: too early before 6 plies is not an issue now; Black declines White's offer
      await white.page.getByTestId("draw-offer").click();
      await expect(black.page.getByTestId("draw-incoming")).toBeVisible({ timeout: 10_000 });
      await black.page.getByTestId("draw-decline").click();
      await expect(black.page.getByTestId("draw-incoming")).toHaveCount(0);
      await expect(white.page.getByTestId("draw-offer")).toBeEnabled({ timeout: 10_000 });

      // Black resigns → White wins, rating 1000 → 1020 / 980 on both screens
      await black.page.getByTestId("resign").click();
      await black.page.getByTestId("resign-confirm").click();
      for (const p of [white, black]) await expect(p.page.getByTestId("match-result")).toBeVisible({ timeout: 10_000 });
      await expect(white.page.getByTestId("match-result")).toHaveAttribute("data-outcome", "win");
      await expect(black.page.getByTestId("match-result")).toHaveAttribute("data-outcome", "loss");
      await expect(white.page.getByTestId("rating-change")).toContainText("1000 → 1020");
      await expect(black.page.getByTestId("rating-change")).toContainText("1000 → 980");

      // exactly once: more polls / a reload / a repeated resign never change the rating again
      await white.page.reload();
      await expect(white.page.getByTestId("rating-change")).toContainText("1000 → 1020", { timeout: 15_000 });
      expect((await call("POST", `/matches/${id}/resign`, black.token)).status).toBe(409);
      const meW = await call("GET", "/me", white.token);
      const meB = await call("GET", "/me", black.token);
      expect([meW.json.rating, meW.json.wins, meW.json.games]).toEqual([1020, 1, 1]);
      expect([meB.json.rating, meB.json.losses, meB.json.games]).toEqual([980, 1, 1]);

      // leaderboard (public fields only) and the personal position
      await white.page.goto("/spiele/dame/rangliste");
      await expect(white.page.getByTestId("lb-me")).toContainText("1020", { timeout: 15_000 });
      const board = await call("GET", "/leaderboard", white.token);
      for (const row of board.json.items) expect(Object.keys(row).sort()).not.toEqual(expect.arrayContaining(["email"]));
      expect(JSON.stringify(board.json)).not.toContain("@example.com");

      // profile statistics + history and the replay of the finished game
      await white.page.goto("/spiele/dame");
      await expect(white.page.getByTestId("stats-rating")).toHaveText("1020", { timeout: 15_000 });
      await expect(white.page.getByTestId("recent-games")).toContainText("Sieg");
      await white.page.getByTestId("history-replay").first().click();
      await expect(white.page.getByTestId("checkers-replay")).toBeVisible({ timeout: 15_000 });
      await expect(white.page.getByTestId("replay-step")).toContainText("8");
      await white.page.getByTestId("replay-first").click();
      await expect(white.page.getByTestId("replay-step")).toContainText("0");
      await white.page.getByTestId("replay-next").click();
      await expect(white.page.getByTestId("replay-step")).toContainText("1");

      // a stranger can neither read the match nor its replay
      const stranger = await apiToken(await createStudent(), PASSWORD);
      expect((await call("GET", `/matches/${id}`, stranger)).status).toBe(403);
      expect((await call("GET", `/matches/${id}/replay`, stranger)).status).toBe(404);
      expect((await call("POST", `/matches/${id}/move`, stranger, { ply: 8, path: [30, 25] })).status).toBe(403);
    } finally {
      await a.ctx.close();
      await b.ctx.close();
    }
  });

  test("friend room: private code, friendly game, early resign is cancelled without rating", async ({ browser }) => {
    test.setTimeout(120_000);
    const a = await player(browser);
    const b = await player(browser);
    try {
      await a.page.goto("/spiele/dame");
      await b.page.goto("/spiele/dame");
      await b.page.getByTestId("room-code-input").fill("ZZZZZ9");
      await b.page.getByTestId("room-join").click();
      await expect(b.page.getByTestId("room-error")).toBeVisible();

      await a.page.getByTestId("room-create").click();
      await expect(a.page.getByTestId("room-waiting")).toBeVisible({ timeout: 15_000 });
      const code = (await a.page.getByTestId("room-code").innerText()).trim();
      expect(code).toMatch(/^[A-Z0-9]{6}$/);

      await b.page.getByTestId("room-code-input").fill(code);
      await b.page.getByTestId("room-join").click();
      for (const p of [a, b]) {
        await expect(p.page.getByTestId("checkers-match")).toBeVisible({ timeout: 20_000 });
        await expect(p.page.getByTestId("match-mode")).toHaveText("Freundschaftsspiel");
      }
      expect(a.page.url()).toBe(b.page.url());
      const id = a.page.url().split("/").pop()!;

      const colorA = await a.page.getByTestId("checkers-board").getAttribute("data-my-color");
      const [white, black] = colorA === "w" ? [a, b] : [b, a];
      await apiMove(white, id);
      await expect(black.page.getByTestId("checkers-board")).toHaveAttribute("data-ply", "1", { timeout: 10_000 });
      await black.page.getByTestId("resign").click();
      await black.page.getByTestId("resign-confirm").click();
      for (const p of [white, black]) await expect(p.page.getByTestId("match-result")).toHaveAttribute("data-outcome", "cancelled", { timeout: 10_000 });
      expect((await call("GET", "/me", white.token)).json.rating).toBe(1000);
      expect((await call("GET", "/me", black.token)).json.games).toBe(0);
    } finally {
      await a.ctx.close();
      await b.ctx.close();
    }
  });
});

test.describe("VIZU Dame — admin", () => {
  test.skip(({ isMobile }) => isMobile, "desktop admin panel");

  test("Game Management: overview, matches, words, settings (Super Admin); students are refused", async ({ page }) => {
    test.setTimeout(120_000);
    await useLanguage(page, "de");
    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/games/checkers");
    await expect(page.getByTestId("admin-checkers-overview")).toContainText("Laufende Partien", { timeout: 20_000 });

    await page.getByTestId("admin-checkers-tab-matches").click();
    await expect(page.getByTestId("admin-checkers-matches")).toBeVisible({ timeout: 15_000 });
    await page.getByTestId("admin-checkers-filter-status").selectOption("finished");
    await expect(page.getByTestId("admin-checkers-match-row").first()).toBeVisible({ timeout: 15_000 });
    await page.getByTestId("admin-checkers-match-row").first().click();
    await expect(page.getByTestId("admin-checkers-match-detail")).toBeVisible();
    await expect(page.getByTestId("checkers-board")).toBeVisible();

    await page.getByTestId("admin-checkers-tab-players").click();
    await expect(page.getByTestId("admin-checkers-players")).toBeVisible({ timeout: 15_000 });
    await page.getByTestId("admin-checkers-tab-suspicious").click();
    await expect(page.getByTestId("admin-checkers-suspicious")).toBeVisible({ timeout: 15_000 });
    await page.getByTestId("admin-checkers-tab-reports").click();
    await expect(page.getByTestId("admin-checkers-reports").or(page.getByText("Keine Meldungen."))).toBeVisible({ timeout: 15_000 });

    // motivation cards: add a unique German–Uzbek card, then switch it off
    await page.getByTestId("admin-checkers-tab-words").click();
    const word = `Testwort${Date.now().toString(36)}`;
    await page.getByTestId("admin-checkers-word-de").fill(word);
    await page.getByTestId("admin-checkers-word-uz").fill("Sinov so‘zi");
    await page.getByTestId("admin-checkers-word-add").click();
    const row = page.locator("tr", { hasText: word });
    await expect(row).toBeVisible({ timeout: 15_000 });
    await row.getByRole("button", { name: "Deaktivieren" }).click();
    await expect(row.getByRole("button", { name: "Aktivieren" })).toBeVisible({ timeout: 10_000 });

    // settings: the Super Admin can change a value (restored right away)
    await page.getByTestId("admin-checkers-tab-settings").click();
    const input = page.getByTestId("admin-checkers-setting-reconnect_seconds");
    await expect(input).toBeEnabled({ timeout: 15_000 });
    const original = await input.inputValue();
    await input.fill(String(Number(original) + 5));
    const save = page.getByTestId("admin-checkers-settings-save");
    await save.click();
    await expect(save).toBeDisabled({ timeout: 10_000 }); // saved: nothing left to save
    await expect(input).toHaveValue(String(Number(original) + 5));
    await input.fill(original);
    await save.click();
    await expect(save).toBeDisabled({ timeout: 10_000 });
    await expect(input).toHaveValue(original);

    // RBAC: a student gets 403 on every admin route
    const student = await apiToken(await createStudent(), PASSWORD);
    for (const path of ["/overview", "/matches", "/players", "/suspicious", "/reports", "/words", "/settings"]) {
      expect((await call("GET", path, student, undefined, ADMIN_API)).status, path).toBe(403);
    }
    expect((await call("PUT", "/settings", student, { values: { match_minutes: 1 } }, ADMIN_API)).status).toBe(403);
  });
});

test.describe("VIZU Dame — phone viewport", () => {
  test.skip(({ isMobile }) => isMobile, "builds its own Pixel 7 contexts");

  test("two phones: touch moves, board fits the screen, one card per move", async ({ browser }) => {
    test.setTimeout(150_000);
    const a = await player(browser, { ...devices["Pixel 7"] });
    const b = await player(browser, { ...devices["Pixel 7"] });
    try {
      const { white, black } = await quickMatch(a, b);
      const vw = white.page.viewportSize()!.width;
      for (const p of [white, black]) {
        await noHorizontalScroll(p.page);
        const box = (await p.page.getByTestId("checkers-board").boundingBox())!;
        expect(box.x).toBeGreaterThanOrEqual(0);
        expect(box.x + box.width).toBeLessThanOrEqual(vw + 1);
        expect(box.width).toBeGreaterThan(280);
      }
      await tapSquare(white, 31, true);
      await tapSquare(white, 27, true);
      await expect(white.page.getByTestId("checkers-board")).toHaveAttribute("data-ply", "1");
      await expect(black.page.getByTestId("checkers-board")).toHaveAttribute("data-ply", "1", { timeout: 10_000 });
      await expect(white.page.getByTestId("vocab-card")).toHaveCount(1);
      await expect(black.page.getByTestId("vocab-card")).toHaveCount(1, { timeout: 5_000 });
      await expect(black.page.getByTestId("vocab-card")).toHaveCount(0, { timeout: 6_000 });
      await tapSquare(black, 20, true);
      await tapSquare(black, 24, true);
      await expect(white.page.getByTestId("checkers-board")).toHaveAttribute("data-ply", "2", { timeout: 10_000 });
      await noHorizontalScroll(white.page);
    } finally {
      await a.ctx.close();
      await b.ctx.close();
    }
  });
});
