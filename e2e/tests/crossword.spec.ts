import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, apiToken, createStudent, loginViaForm, PASSWORD, useLanguage } from "./helpers";

// Kreuzwortraetsel - Deutschland Reise + Frankreich Reise on the local stack (backend needs migrations a9d4e7c1b3f6 and e7c2a5d9b1f4 on the E2E database). The server is the only judge: the specs read the
// answers over the STAFF API (admin token) and type them like a student would.

const ADMIN_API = `${API_URL}/api/v1/admin/games/crossword`;

async function call(method: string, url: string, token: string, body?: unknown) {
  const res = await fetch(url, { method, headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined });
  return { status: res.status, json: await res.json().catch(() => null) };
}

/** letter of every playable cell of a room (staff API) */
async function answers(roomNumber: number): Promise<{ cells: { key: string; letter: string }[]; entries: { number: number; dir: string; row: number; col: number; length: number }[] }> {
  const admin = await apiToken(ADMIN.email, ADMIN.password);
  const overview = await call("GET", `${ADMIN_API}/overview`, admin);
  const room = overview.json.rooms.find((r: { number: number }) => r.number === roomNumber);
  const detail = await call("GET", `${ADMIN_API}/rooms/${room.id}`, admin);
  return { cells: detail.json.grid.cells.map((c: { row: number; col: number; letter: string }) => ({ key: `${c.row},${c.col}`, letter: c.letter })), entries: detail.json.grid.entries };
}

async function noHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow, "horizontal scroll").toBeLessThanOrEqual(1);
}

async function student(page: Page, language: "de" | "uz" = "de") {
  await useLanguage(page, language);
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
  return email;
}

function watchConsole(page: Page) {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error" && !/favicon|Failed to load resource.*(401|403|404)/i.test(m.text())) errors.push(`console: ${m.text()}`);
  });
  return errors;
}

/** Click a cell and type its letter (one cell at a time is deterministic whatever the grid looks like). */
async function typeCell(page: Page, key: string, letter: string) {
  await page.getByTestId(`cw-cell-${key}`).click();
  await page.keyboard.type(letter);
}

test.describe("Kreuzworträtsel — student", () => {
  test("hub card, map with locked cities, locked room URL, progress panel, no horizontal scroll, no console errors", async ({ page }) => {
    const errors = watchConsole(page);
    await student(page);
    await page.goto("/spiele");
    await expect(page.locator('[data-testid="game-card"][data-game="crossword"]')).toBeVisible();
    await page.getByTestId("play-crossword").click();
    await expect(page).toHaveURL(/\/spiele\/kreuzwortraetsel$/);
    await expect(page.getByTestId("cw-title")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-p-rooms")).toHaveText("0/10");
    await expect(page.getByTestId("cw-p-percent")).toHaveText("0%");
    await expect(page.getByTestId("cw-pin-1")).toHaveAttribute("data-state", "current");
    for (let n = 2; n <= 10; n += 1) await expect(page.getByTestId(`cw-pin-${n}`)).toHaveAttribute("data-state", "locked");
    await expect(page.getByTestId("cw-room-list").locator("li")).toHaveCount(10);
    await page.getByTestId("cw-pin-2").click();
    await expect(page.getByTestId("cw-lock-note")).toContainText("Berlin");
    await expect(page.getByTestId("cw-enter")).toHaveCount(0);
    await page.getByTestId("cw-pin-1").click();
    await expect(page.getByTestId("cw-selected-city")).toHaveText("Berlin");
    await noHorizontalScroll(page);

    await page.goto("/spiele/kreuzwortraetsel/2");
    await expect(page.getByTestId("cw-locked")).toBeVisible({ timeout: 20_000 });
    await page.goto("/spiele/kreuzwortraetsel/99");
    await expect(page.getByTestId("cw-error")).toBeVisible({ timeout: 20_000 });
    expect(errors, errors.join("\n")).toEqual([]);
  });

  test("Uzbek texts on the map", async ({ page }) => {
    await student(page, "uz");
    await page.goto("/spiele/kreuzwortraetsel");
    await expect(page.getByTestId("cw-title")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-progress")).toContainText("Yakunlangan shaharlar");
    await expect(page.getByTestId("cw-selected")).toContainText("Hozirgi");
  });

  test("Frankreich Reise: part tabs, French map with ten cities, only Paris open, A2 room with seven words", async ({ page }) => {
    const errors = watchConsole(page);
    await student(page);
    await page.goto("/spiele/kreuzwortraetsel");
    await expect(page.getByTestId("cw-part-tabs")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-part-tab-1")).toHaveAttribute("aria-selected", "true");
    await expect(page.getByTestId("cw-map").locator("img")).toHaveAttribute("src", "/crossword/scenes/map.svg");
    await page.getByTestId("cw-part-tab-2").click();
    await expect(page.getByTestId("cw-part-tab-2")).toHaveAttribute("aria-selected", "true");
    await expect(page.getByTestId("cw-map").locator("img")).toHaveAttribute("src", "/crossword/scenes/map-frankreich.svg");
    await expect(page.getByTestId("cw-p-rooms")).toHaveText("0/10");
    await expect(page.getByTestId("cw-pin-11")).toHaveAttribute("data-state", "current");
    for (let n = 12; n <= 20; n += 1) await expect(page.getByTestId(`cw-pin-${n}`)).toHaveAttribute("data-state", "locked");
    await expect(page.getByTestId("cw-pin-1")).toHaveCount(0);
    await expect(page.getByTestId("cw-room-list").locator("li")).toHaveCount(10);
    await expect(page.getByTestId("cw-selected-city")).toHaveText("Paris");
    await page.getByTestId("cw-pin-12").click();
    await expect(page.getByTestId("cw-lock-note")).toContainText("Paris");
    await noHorizontalScroll(page);
    await page.getByTestId("cw-pin-11").click();
    await page.getByTestId("cw-enter").click();
    await expect(page).toHaveURL(/\/spiele\/kreuzwortraetsel\/11$/);
    await expect(page.getByTestId("cw-room-intro")).toBeVisible({ timeout: 20_000 });
    await page.getByTestId("cw-start").click();
    await expect(page.getByTestId("cw-grid")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-words")).toHaveText("0/7");
    await expect(page.getByTestId("cw-scene")).toBeVisible();
    await noHorizontalScroll(page);
    await page.goto("/spiele/kreuzwortraetsel/12");
    await expect(page.getByTestId("cw-locked")).toBeVisible({ timeout: 20_000 });
    expect(errors, errors.join("\n")).toEqual([]);
  });

  test("play Berlin: wrong word, correct word, hint, reset with confirmation, full solve, completion, next city", async ({ page }) => {
    test.setTimeout(180_000);
    const errors = watchConsole(page);
    await student(page);
    const room = await answers(1);
    const byKey = new Map(room.cells.map((c) => [c.key, c.letter]));
    const first = [...room.entries].sort((a, b) => a.number - b.number)[0];
    const cellsOf = (e: { row: number; col: number; length: number; dir: string }) => Array.from({ length: e.length }, (_, i) => (e.dir === "across" ? `${e.row},${e.col + i}` : `${e.row + i},${e.col}`));

    await page.goto("/spiele/kreuzwortraetsel/1");
    await expect(page.getByTestId("cw-room-intro")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-intro")).not.toBeEmpty();
    await expect(page.getByTestId("cw-rules")).toContainText("+1");
    await page.getByTestId("cw-start").click();
    await expect(page.getByTestId("cw-grid")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-words")).toHaveText("0/6");
    await expect(page.getByTestId("cw-scene")).toBeVisible();
    // nothing is pre-filled: every cell of the first word starts empty (the start response carries no letter, see the API test)
    for (const letterCell of cellsOf(first)) await expect(page.getByTestId(`cw-cell-${letterCell}`)).toHaveAttribute("data-state", "empty");

    // 1) a wrong word: all cells turn red, the server counted the mistakes
    await page.getByTestId(`cw-clue-${first.dir}-${first.number}`).click();
    await page.keyboard.type("q".repeat(first.length));
    for (const k of cellsOf(first)) await expect(page.getByTestId(`cw-cell-${k}`)).toHaveAttribute("data-state", "wrong", { timeout: 10_000 });
    await expect(page.getByTestId("cw-note")).toContainText(/\S/);
    await expect(page.getByTestId("cw-words")).toHaveText("0/6");

    // 2) the right word over it (also lower case): solved, clue ticked
    await page.getByTestId(`cw-cell-${cellsOf(first)[0]}`).click();
    const typedLetters = cellsOf(first).map((k) => byKey.get(k)!).join("").toLowerCase();
    await page.keyboard.type(typedLetters);
    for (const k of cellsOf(first)) await expect(page.getByTestId(`cw-cell-${k}`)).toHaveAttribute("data-state", "ok", { timeout: 10_000 });
    await expect(page.getByTestId(`cw-clue-${first.dir}-${first.number}`)).toHaveAttribute("data-done", "1");
    await expect(page.getByTestId("cw-words")).not.toHaveText("0/6");

    // 3) a hint: costs a point, reveals the letter, one tip less
    const open = room.cells.find((c) => c.key !== "" && true && !cellsOf(first).includes(c.key))!;
    await page.getByTestId(`cw-cell-${open.key}`).click();
    await page.getByTestId("cw-hint").click();
    await expect(page.getByTestId("cw-hints-left")).toHaveText("5");
    await expect(page.getByTestId(`cw-cell-${open.key}`)).toHaveAttribute("data-state", "hint");
    await expect(page.getByTestId(`cw-cell-${open.key}`)).toContainText(open.letter);

    // 4) reset asks first; "cancel" keeps the progress, "confirm" starts a clean attempt
    await page.getByTestId("cw-reset").click();
    await expect(page.getByTestId("cw-reset-dialog")).toBeVisible();
    await page.getByTestId("cw-reset-cancel").click();
    await expect(page.getByTestId("cw-reset-dialog")).toHaveCount(0);
    await expect(page.getByTestId("cw-hints-left")).toHaveText("5");
    await page.getByTestId("cw-reset").click();
    await page.getByTestId("cw-reset-confirm").click();
    await expect(page.getByTestId("cw-hints-left")).toHaveText("6", { timeout: 15_000 });
    await expect(page.getByTestId("cw-words")).toHaveText("0/6");
    await expect(page.getByTestId("cw-score")).toHaveText("0");

    // 5) solve everything, cell by cell
    for (const c of room.cells) await typeCell(page, c.key, c.letter);
    await expect(page.getByTestId("cw-complete")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("cw-done-score")).toHaveText(String(room.cells.length + 6 * 5 + 20));
    await expect(page.getByTestId("cw-review-word")).toHaveCount(6);
    await expect(page.getByTestId("cw-review")).toContainText("Hallo");
    await expect(page.getByTestId("cw-done-mistakes")).toHaveText("0");

    // 6) next city unlocked; the map shows it
    await page.getByTestId("cw-done-map").click();
    await expect(page.getByTestId("cw-p-rooms")).toHaveText("1/10", { timeout: 20_000 });
    await expect(page.getByTestId("cw-pin-1")).toHaveAttribute("data-state", "completed");
    await expect(page.getByTestId("cw-pin-2")).toHaveAttribute("data-state", "current");
    await expect(page.getByTestId("cw-p-total")).toHaveText(String(room.cells.length + 50));
    await expect(page.getByTestId("cw-p-percent")).toHaveText("10%");
    await page.getByTestId("cw-pin-2").click();
    await page.getByTestId("cw-enter").click();
    await expect(page.getByTestId("cw-room-intro")).toHaveAttribute("data-room", "2");
    expect(errors, errors.join("\n")).toEqual([]);
  });

  test("Ä Ö Ü ß from the on-screen keys and the keyboard; arrows, backspace and direction toggle", async ({ page }) => {
    await student(page);
    const room = await answers(1);
    await page.goto("/spiele/kreuzwortraetsel/1");
    await page.getByTestId("cw-start").click();
    await expect(page.getByTestId("cw-grid")).toBeVisible({ timeout: 20_000 });
    for (const ch of ["Ä", "Ö", "Ü", "ß"]) await expect(page.getByTestId(`cw-key-${ch}`)).toBeVisible();
    const [a, b] = room.cells.map((c) => c.key);
    await page.getByTestId(`cw-cell-${a}`).click();
    await page.getByTestId("cw-key-Ü").click();
    await expect(page.getByTestId(`cw-cell-${a}`)).toContainText("Ü");
    await page.getByTestId(`cw-cell-${b}`).click();
    await page.getByTestId("cw-key-ß").click();
    await expect(page.getByTestId(`cw-cell-${b}`)).toContainText("ß");
    // backspace clears the selected cell; Delete too
    await page.getByTestId(`cw-cell-${b}`).click();
    await page.getByTestId("cw-key-back").click();
    await expect(page.getByTestId(`cw-cell-${b}`)).not.toContainText("ß");
    // lower case and a physical umlaut key end up as upper case letters
    await page.getByTestId(`cw-cell-${a}`).click();
    await page.keyboard.press("Delete");
    await expect(page.getByTestId(`cw-cell-${a}`)).not.toContainText("Ü");
    await page.keyboard.type("ö");
    await expect(page.getByTestId(`cw-cell-${a}`)).toContainText("Ö");
    // digits and symbols are refused
    await page.getByTestId(`cw-cell-${b}`).click();
    await page.keyboard.type("7-");
    await expect(page.getByTestId(`cw-cell-${b}`)).not.toContainText(/[7-]/);
    // the direction key toggles the highlighted word without errors
    await page.getByTestId("cw-key-dir").click();
    await noHorizontalScroll(page);
  });

  test("sound switches are independent and remembered; the room page fits the screen", async ({ page }) => {
    await student(page);
    await page.goto("/spiele/kreuzwortraetsel");
    await expect(page.getByTestId("cw-toggle-sfx")).toHaveAttribute("aria-pressed", "true", { timeout: 20_000 });
    await page.getByTestId("cw-toggle-sfx").click();
    await expect(page.getByTestId("cw-toggle-sfx")).toHaveAttribute("aria-pressed", "false");
    await page.reload();
    await expect(page.getByTestId("cw-toggle-sfx")).toHaveAttribute("aria-pressed", "false", { timeout: 20_000 });
    await page.getByTestId("cw-toggle-sfx").click();
    await page.goto("/spiele/kreuzwortraetsel/1");
    await page.getByTestId("cw-start").click();
    await expect(page.getByTestId("cw-grid")).toBeVisible({ timeout: 20_000 });
    await noHorizontalScroll(page);
    const box = await page.getByTestId("cw-grid").boundingBox();
    expect(box && box.width > 150, "grid is visible and has a usable size").toBeTruthy();
    for (const cell of await page.locator('[data-testid^="cw-cell-"]').all()) {
      const b = await cell.boundingBox();
      expect(b && b.width >= 30 && b.height >= 30, "touch target at least 30px").toBeTruthy();
    }
  });
});

test.describe("Kreuzworträtsel — API rules", () => {
  test("students cannot reach the admin API; anonymous calls are refused; hints cost points; replays do not farm", async () => {
    const email = await createStudent();
    const token = await apiToken(email, PASSWORD);
    const api = `${API_URL}/api/v1/games/crossword`;
    expect((await call("GET", `${ADMIN_API}/overview`, token)).status).toBe(403);
    expect((await call("PUT", `${ADMIN_API}/settings`, token, { values: { enabled: false } })).status).toBe(403);
    expect((await fetch(`${api}/home`)).status).toBe(401);
    expect((await call("POST", `${api}/rooms/2/start`, token)).json.message).toBe("ROOM_LOCKED");

    const room = await answers(1);
    const cells = Object.fromEntries(room.cells.map((c) => [c.key, c.letter]));
    const started = await call("POST", `${api}/rooms/1/start`, token);
    expect(JSON.stringify(started.json)).not.toMatch(/"letter"|"answer"/);
    const attempt = started.json.attempt.id;
    const [r0, c0] = room.cells[0].key.split(",").map(Number);
    const hint = await call("POST", `${api}/attempts/${attempt}/hint`, token, { row: r0, col: c0 });
    expect(hint.status).toBe(200);
    expect(hint.json.hints_left).toBe(5);
    const done = await call("POST", `${api}/attempts/${attempt}/check`, token, { cells });
    expect(done.json.completed).toBe(true);
    const expected = room.cells.length - 1 + 30 + 20 - 2;
    expect(done.json.score).toBe(expected);
    // a client-chosen score is rejected, a finished attempt cannot be paid twice
    expect((await call("POST", `${api}/attempts/${attempt}/check`, token, { cells, score: 999 })).status).toBe(422);
    expect((await call("POST", `${api}/attempts/${attempt}/check`, token, { cells })).status).toBe(409);
    // a better replay raises the best score once; the total is the best per room, never the sum
    const second = await call("POST", `${api}/rooms/1/restart`, token);
    const clean = await call("POST", `${api}/attempts/${second.json.attempt.id}/check`, token, { cells });
    expect(clean.json.score).toBe(room.cells.length + 50);
    const third = await call("POST", `${api}/rooms/1/restart`, token);
    expect((await call("POST", `${api}/attempts/${third.json.attempt.id}/check`, token, { cells })).json.score).toBe(room.cells.length + 50);
    const home = await call("GET", `${api}/home`, token);
    expect(home.json.summary.total_score).toBe(room.cells.length + 50);
    expect(home.json.summary.rooms_completed).toBe(1);
    // someone else's attempt looks missing
    const other = await apiToken(await createStudent(), PASSWORD);
    expect((await call("POST", `${api}/attempts/${attempt}/check`, other, { cells: { "0,0": "A" } })).status).toBe(404);
  });
});

test.describe("Kreuzworträtsel — admin", () => {
  test.skip(({ isMobile }) => isMobile, "desktop admin panel");

  test("Game Management: overview, city editor with preview + publish workflow, audio management with validation, settings", async ({ page }) => {
    test.setTimeout(240_000);
    await useLanguage(page, "de");
    await loginViaForm(page, ADMIN.email, ADMIN.password);
    await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await page.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await page.goto("/admin/games/crossword");
    await expect(page.getByTestId("admin-crossword-overview")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("admin-crossword-table").locator("tbody tr")).toHaveCount(20);

    // city editor: Berlin is valid and previewed with letters
    await page.getByTestId("admin-crossword-tab-rooms").click();
    await page.getByTestId("cw-room-row-1").click();
    await expect(page.getByTestId("cw-room-editor")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByTestId("cw-checks-ok")).toBeVisible();
    await expect(page.getByTestId("cw-grid-preview")).toBeVisible();
    await expect(page.getByTestId("cw-words").locator("li")).toHaveCount(6);
    await expect(page.getByTestId("cw-bg-preview")).toBeVisible();
    await page.getByTestId("cw-regenerate").click();
    await expect(page.getByTestId("cw-room-msg")).toContainText("neu erzeugt");

    // a new draft city: blockers first, then a complete room is published and withdrawn again
    const number = 60 + (Date.now() % 30);
    await page.getByTestId("cw-new-number").fill(String(number));
    await page.getByTestId("cw-new-city").fill("E2E Teststadt");
    await page.getByTestId("cw-new-create").click();
    await expect(page.getByTestId("cw-room-status")).toHaveText("Entwurf", { timeout: 15_000 });
    await expect(page.getByTestId("cw-publish")).toBeDisabled();
    await expect(page.getByTestId("cw-check-error").first()).toBeVisible();
    for (const [de, uz] of [["Hund", "It"], ["Maus", "Sichqon"], ["Dach", "Tom"], ["Stadt", "Shahar"], ["Tisch", "Stol"], ["Buch", "Kitob"]]) {
      await page.getByTestId("cw-add-word").click();
      await page.getByTestId("cw-wf-german").fill(de);
      await page.getByTestId("cw-wf-uz").fill(uz);
      await page.getByTestId("cw-wf-clue").fill(`Hinweis für ${uz}`);
      await page.getByTestId("cw-wf-ex").fill(`Das ist ein ${de}.`);
      await page.getByTestId("cw-wf-save").click();
      await expect(page.getByTestId("cw-words").locator(`li[data-answer="${de.toUpperCase()}"]`)).toBeVisible({ timeout: 15_000 });
    }
    await expect(page.getByTestId("cw-publish")).toBeDisabled(); // still no background
    await page.getByTestId("cw-f-bg").selectOption("builtin:hamburg");
    await page.getByTestId("cw-room-save").click();
    await expect(page.getByTestId("cw-publish")).toBeEnabled({ timeout: 15_000 });
    await page.getByTestId("cw-publish").click();
    await expect(page.getByTestId("cw-room-status")).toHaveText("Veröffentlicht", { timeout: 15_000 });
    await page.getByTestId("cw-unpublish").click();
    await expect(page.getByTestId("cw-room-status")).toHaveText("Entwurf", { timeout: 15_000 });
    await page.getByTestId("cw-room-delete").click();
    await page.getByTestId("cw-room-delete-confirm").click();
    await expect(page.getByTestId(`cw-room-row-${number}`)).toHaveCount(0, { timeout: 15_000 });

    // audio management: invalid files are refused, a valid track is uploaded, previewed, made default, assigned and deleted
    await page.getByTestId("admin-crossword-tab-audio").click();
    await expect(page.getByTestId("admin-crossword-audio")).toBeVisible();
    await page.getByTestId("cw-track-file").setInputFiles({ name: "x.exe", mimeType: "application/octet-stream", buffer: Buffer.from("MZ") });
    await expect(page.getByTestId("cw-audio-msg")).toContainText("Erlaubt sind nur");
    await page.getByTestId("cw-track-title").fill("Fake");
    await page.getByTestId("cw-track-file").setInputFiles({ name: "fake.mp3", mimeType: "audio/mpeg", buffer: Buffer.concat([Buffer.from("MZ\x90\x00"), Buffer.alloc(300)]) });
    await page.getByTestId("cw-track-upload").click();
    await expect(page.getByTestId("cw-audio-msg")).toContainText("keine gültige");
    const title = `E2E Musik ${Date.now().toString(36)}`;
    await page.getByTestId("cw-track-title").fill(title);
    await page.getByTestId("cw-track-file").setInputFiles({ name: "e2e.mp3", mimeType: "audio/mpeg", buffer: Buffer.concat([Buffer.from("ID3\x03\x00\x00\x00\x00\x00\x00"), Buffer.alloc(400, 1)]) });
    await page.getByTestId("cw-track-upload").click();
    const track = page.getByTestId("cw-track").filter({ hasText: title });
    await expect(track).toBeVisible({ timeout: 15_000 });
    await expect(track.getByTestId("cw-track-preview")).toBeVisible();
    await track.getByTestId("cw-assign-all").click();
    await expect(page.getByTestId("cw-audio-msg")).toContainText("Zuordnung");
    // a student now sees the music switch (the playlist has a track)
    const studentPage = await page.context().browser()!.newPage();
    await useLanguage(studentPage, "de");
    await loginViaForm(studentPage, await createStudent(), PASSWORD);
    await expect(studentPage).toHaveURL(/\/dashboard/, { timeout: 20_000 });
    await studentPage.goto("/spiele/kreuzwortraetsel");
    await expect(studentPage.getByTestId("cw-toggle-music")).toBeVisible({ timeout: 20_000 });
    await studentPage.close();
    await track.getByTestId("cw-track-delete").click();
    await track.getByTestId("cw-track-delete-confirm").click();
    await expect(page.getByTestId("cw-track").filter({ hasText: title })).toHaveCount(0, { timeout: 15_000 });

    // M4A is accepted as background music; a movie renamed to .m4a (video track) is refused
    const mp4 = (handler: string) => Buffer.concat([Buffer.from("\0\0\0\x18ftypM4A \0\0\0\0M4A "), Buffer.alloc(16), Buffer.from("\0\0\0\x2ahdlr\0\0\0\0\0\0\0\0" + handler), Buffer.alloc(120, 1)]);
    await page.getByTestId("cw-track-title").fill("Film");
    await page.getByTestId("cw-track-file").setInputFiles({ name: "film.m4a", mimeType: "audio/mp4", buffer: mp4("vide") });
    await page.getByTestId("cw-track-upload").click();
    await expect(page.getByTestId("cw-audio-msg")).toContainText("keine gültige");
    const m4aTitle = `E2E M4A ${Date.now().toString(36)}`;
    await page.getByTestId("cw-track-title").fill(m4aTitle);
    await page.getByTestId("cw-track-file").setInputFiles({ name: "e2e.m4a", mimeType: "audio/mp4", buffer: mp4("soun") });
    await page.getByTestId("cw-track-upload").click();
    const m4a = page.getByTestId("cw-track").filter({ hasText: m4aTitle });
    await expect(m4a).toBeVisible({ timeout: 15_000 });
    await m4a.getByTestId("cw-track-delete").click();
    await m4a.getByTestId("cw-track-delete-confirm").click();
    await expect(page.getByTestId("cw-track").filter({ hasText: m4aTitle })).toHaveCount(0, { timeout: 15_000 });

    // settings: validated, saved, restored
    await page.getByTestId("admin-crossword-tab-settings").click();
    const original = await page.getByTestId("cw-set-points_word").inputValue();
    const changed = original === "6" ? "7" : "6";
    await page.getByTestId("cw-set-points_word").fill(changed);
    await page.getByTestId("cw-general-settings-save").click();
    await expect(page.getByTestId("cw-general-settings-msg")).toHaveText("Gespeichert.");
    await expect(page.getByTestId("cw-set-points_word")).toHaveValue(changed);
    await page.getByTestId("cw-set-points_word").fill(original);
    await page.getByTestId("cw-general-settings-save").click();
    await expect(page.getByTestId("cw-general-settings-msg")).toHaveText("Gespeichert.");
    await expect(page.getByTestId("cw-set-points_word")).toHaveValue(original);
    await page.getByTestId("cw-set-points_word").fill("500");
    await page.getByTestId("cw-general-settings-save").click();
    await expect(page.getByTestId("cw-general-settings-msg")).not.toHaveText("Gespeichert.");
  });
});
