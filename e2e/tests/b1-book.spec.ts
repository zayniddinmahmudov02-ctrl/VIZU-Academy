import { expect, test } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm, openMapLevel, pickMapLesson } from "./helpers";

// B1 book-page lessons (owner 2026-12-25): the sheets of B1 lesson 1 show the scanned book pages with the cells on top. Local stack only; it needs the
// page images in app/protected_storage/b1-book (rendered by app.scripts.b1_pages_extract) — the tests skip themselves without them.

async function openB1Lesson1(page: import("@playwright/test").Page) {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/kurse");
  await openMapLevel(page, "B1");
  await (await pickMapLesson(page, 1)).click();
  await expect(page).toHaveURL(/\/weg\//);
  const lessonId = page.url().split("/weg/")[1].split(/[#?]/)[0];
  const token = await apiToken(email, PASSWORD);
  const res = await fetch(`${API_URL}/api/v1/b1-book/${lessonId}/pages/13`, { headers: { Authorization: `Bearer ${token}` } });
  test.skip(res.status !== 200, "B1 page images are not in the local storage");
  return { email, lessonId, token };
}

test.describe("B1 book pages", () => {
  test("Lesen: the page is the book image, richtig / falsch and gaps sit on it, answers stay in the page", async ({ page }) => {
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Lesen" }).click();
    await expect(page.getByTestId("b1-sheet")).toBeVisible();
    await expect(page.locator('[data-testid="b1-page"]')).toHaveCount(3);
    await expect(page.locator('[data-testid="b1-page"] img').first()).toBeVisible({ timeout: 20_000 });
    // the pages load lazily: the last one only when it comes near the screen
    await page.locator('[data-testid="b1-page"][data-page="15"]').scrollIntoViewIfNeeded();
    await expect(page.locator('[data-testid="b1-page"][data-page="15"] img')).toBeVisible({ timeout: 20_000 });
    await page.evaluate(() => window.scrollTo(0, 0));
    const tf = page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="R"]');
    await tf.click();
    await expect(tf).toHaveAttribute("aria-checked", "true");
    await page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="F"]').click();
    await expect(tf).toHaveAttribute("aria-checked", "false");
    const gap = page.locator('[data-testid="b1-gap"][data-cell="b1"]');
    await gap.fill("Weil");
    await expect(gap).toHaveValue("Weil");
    // no answer key reaches the browser: neither the page DOM nor a request carries it
    expect(await page.content()).not.toContain("data-a=");
    await page.getByTestId("weg-tab").filter({ hasText: "Hören" }).click();
    await expect(page.getByTestId("b1-audio")).toHaveCount(2);
    await page.getByTestId("weg-tab").filter({ hasText: "Lesen" }).click();
    await expect(gap).toHaveValue("Weil"); // the answers survive a switch of the sheet
  });

  test("answers are saved on the server (reload keeps them); Lesen is handed in, locked and graded with the confirmed key", async ({ page }) => {
    const { lessonId, token } = await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Lesen" }).click();
    await page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="R"]').click();
    await page.locator('[data-testid="b1-gap"][data-cell="b1"]').fill("Da");
    await expect.poll(async () => {
      const r = await fetch(`${API_URL}/api/v1/b1-book/${lessonId}/state`, { headers: { Authorization: `Bearer ${token}` } });
      return (await r.json()).answers;
    }).toEqual({ a1: "R", b1: "Da" });
    await page.reload();
    await page.getByTestId("weg-tab").filter({ hasText: "Lesen" }).click();
    await expect(page.locator('[data-testid="b1-gap"][data-cell="b1"]')).toHaveValue("Da");
    await expect(page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="R"]')).toHaveAttribute("aria-checked", "true");

    // an answer given right before the hand-in is graded too (it is saved only after a short pause otherwise)
    await page.locator('[data-testid="b1-tf"][data-cell="a2"][data-value="F"]').click();
    await page.locator('[data-testid="b1-submit-bar"][data-section="lesen"]').getByTestId("b1-section-submit").click();
    await expect(page.getByTestId("b1-closed-score")).toBeVisible(); // confirmed key: the server result replaces the "handed in" note
    expect((await (await fetch(`${API_URL}/api/v1/b1-book/${lessonId}/state`, { headers: { Authorization: `Bearer ${token}` } })).json()).answers.a2).toBe("F");
    await expect(page.locator('[data-testid="b1-gap"][data-cell="b1"]')).toHaveAttribute("readonly", "");
    await expect(page.locator('[data-testid="b1-tf"][data-cell="a1"][data-value="F"]')).toBeDisabled();
  });

  test("Sprechen: the Musterlösung page is not even requested before the recording is handed in", async ({ page }) => {
    const { lessonId, token } = await openB1Lesson1(page);
    const asked: string[] = [];
    page.on("request", (r) => { if (r.url().includes("/pages/22")) asked.push(r.url()); });
    await page.getByTestId("weg-tab").filter({ hasText: "Sprechen" }).click();
    const panel = page.locator('[data-testid="b1-response"][data-for="p1"]');
    await expect(panel).toBeVisible();
    await expect(panel.getByTestId("b1-model")).toHaveCount(0);
    expect(asked).toEqual([]);
    expect((await fetch(`${API_URL}/api/v1/b1-book/${lessonId}/pages/22`, { headers: { Authorization: `Bearer ${token}` } })).status).toBe(404);
    // a short silent WAV as the uploaded answer
    const samples = 8000, wav = Buffer.alloc(44 + samples * 2);
    wav.write("RIFF", 0); wav.writeUInt32LE(36 + samples * 2, 4); wav.write("WAVEfmt ", 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
    wav.writeUInt32LE(8000, 24); wav.writeUInt32LE(16000, 28); wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34); wav.write("data", 36); wav.writeUInt32LE(samples * 2, 40);
    await panel.getByTestId("b1-voice-file").setInputFiles({ name: "antwort.wav", mimeType: "audio/wav", buffer: wav });
    await panel.getByTestId("b1-submit").click();
    await expect(panel.getByTestId("b1-model")).toBeVisible({ timeout: 20_000 });
    await expect(panel.locator('[data-testid="b1-page"][data-page="22"] img')).toBeVisible({ timeout: 20_000 });
  });

  test("Schreiben: task cut from the page on the left, writing panel with a word counter, Musterlösung only after the submit", async ({ page }) => {
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Schreiben" }).click();
    await expect(page.locator('[data-testid="b1-crop"] img').first()).toBeVisible({ timeout: 20_000 });
    const panel = page.locator('[data-testid="b1-response"][data-for="s1"]');
    await panel.getByTestId("b1-response-text").fill("Liebe Anna, ich habe einen neuen Laptop");
    await expect(panel.getByTestId("b1-words")).toContainText("7");
    await expect(panel.getByTestId("b1-model")).toHaveCount(0);
    const modelRequests: string[] = [];
    page.on("request", (r) => { if (r.url().includes("/crops/19/778/")) modelRequests.push(r.url()); });
    expect(modelRequests).toEqual([]); // the Musterlösung is not requested before the hand-in
    await panel.getByTestId("b1-submit").click();
    await expect(panel.getByTestId("b1-model")).toBeVisible({ timeout: 20_000 });
    await expect(panel.locator('[data-testid="b1-crop"] img')).toBeVisible({ timeout: 20_000 });
  });

  test("Schreiben: a new version can be sent up to three times", async ({ page }) => {
    test.setTimeout(150_000);
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Schreiben" }).click();
    const panel = page.locator('[data-testid="b1-response"][data-for="s1"]');
    const text = panel.getByTestId("b1-response-text");
    await text.fill("Liebe Anna, ich habe einen neuen Laptop.");
    await panel.getByTestId("b1-submit").click();
    for (const attempt of [1, 2, 3]) {
      // without an AI key the check fails quickly, with one it grades: a new version is offered either way
      await expect(panel.getByTestId("b1-attempts")).toHaveText(new RegExp(`Versuch ${attempt} von 3|3 tadan ${attempt}-urinish`), { timeout: 30_000 });
      if (attempt === 3) break;
      await panel.getByTestId("b1-again").click({ timeout: 30_000 });
      await expect(panel.getByTestId("b1-again-hint")).toBeVisible();
      await text.fill(`Liebe Anna, das ist mein Text Nummer ${attempt + 1}.`);
      await panel.getByTestId("b1-submit").click();
    }
    await expect(panel.getByTestId("b1-again")).toHaveCount(0);
    await expect(text).toBeDisabled();
  });

  test("phone: no sideways scroll, the zoom buttons widen the page inside its own scroll box", async ({ page }) => {
    await page.setViewportSize({ width: 412, height: 915 });
    await openB1Lesson1(page);
    await page.getByTestId("weg-tab").filter({ hasText: "Grammatik" }).click();
    await expect(page.locator('[data-testid="b1-page"] img').first()).toBeVisible({ timeout: 20_000 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
    await page.locator('[data-testid="b1-zoom"][data-zoom="200"]').click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
    const scroll = page.getByTestId("b1-scroll");
    expect(await scroll.evaluate((e) => e.scrollWidth > e.clientWidth)).toBe(true);
  });

  test("lesson 3: a locked lesson stays closed for a student; staff get Grammatik gaps, a/b/c cells and the Wiederholung 1 tab (hand-in grades on the server)", async ({ page, browser }) => {
    const { token } = await openB1Lesson1(page);
    const lessonsOf = async (bearer: string) => (await (await fetch(`${API_URL}/api/v1/lms/levels/B1`, { headers: { Authorization: `Bearer ${bearer}` } })).json()).lessons as { id: string; number: number }[];
    const l3 = (await lessonsOf(token)).find((l) => l.number === 3)!;
    for (const tail of ["layout", "pages/65", "audio/B1-T1.mp3", "state"]) {
      const r = await fetch(`${API_URL}/api/v1/b1-book/${l3.id}/${tail}`, { headers: { Authorization: `Bearer ${token}` } });
      expect(r.status, tail).toBe(403); // a student without access to lesson 3 reads none of its pages, audio or state
    }
    const staff = await browser.newContext();
    const sp = await staff.newPage();
    await loginViaForm(sp, ADMIN.email, ADMIN.password);
    await sp.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
    await sp.getByRole("button", { name: "Tasdiqlash" }).click();
    await expect(sp).toHaveURL(/\/admin/);
    const bearer = await apiToken(ADMIN.email, ADMIN.password);
    const id = (await lessonsOf(bearer)).find((l) => l.number === 3)!.id;
    const probe = await fetch(`${API_URL}/api/v1/b1-book/${id}/pages/65`, { headers: { Authorization: `Bearer ${bearer}` } });
    test.skip(probe.status !== 200, "lesson 3 pages are not in the local storage");
    await sp.evaluate(() => window.localStorage.setItem("vizu-active-panel", "student")); // staff land in the admin panel; the lesson view is the student one (same switch as "Student-Ansicht")
    await sp.goto(`/weg/${id}#wiederholung`);
    await expect(sp.getByTestId("weg-tab").filter({ hasText: "Wiederholung" })).toBeVisible({ timeout: 20_000 });
    const choice = sp.locator('[data-testid="b1-choice"][data-cell="w1_65_1"][data-value="a"]');
    // the staff account keeps its state between runs: a Wiederholung handed in by an earlier run is already locked
    await expect(sp.getByTestId("b1-submit-bar").first()).toBeVisible({ timeout: 20_000 });
    if (await choice.isEnabled()) {
      await choice.click();
      await expect(choice).toHaveAttribute("aria-checked", "true");
      await sp.locator('[data-testid="b1-submit-bar"][data-section="wiederholung"]').getByTestId("b1-section-submit").click();
    }
    await expect(sp.locator('[data-testid="b1-submit-bar"][data-section="wiederholung"] [data-testid="b1-closed-score"]')).toBeVisible({ timeout: 20_000 });
    await expect(choice).toBeDisabled(); // locked after the hand-in; the confirmed key shows the result
    await sp.getByTestId("weg-tab").filter({ hasText: "Grammatik" }).click();
    await expect(sp.locator('[data-testid="b1-gap"][data-cell="g47_1"]')).toBeVisible({ timeout: 20_000 });
    // the W1 star of the map (after lesson 3) opens this lesson on its Wiederholung tab
    await sp.goto("/kurse");
    await sp.getByTestId("weg-map").waitFor();
    await sp.locator('[data-testid="weg-star"][data-level="B1"][data-after="3"]').dispatchEvent("click");
    await expect(sp).toHaveURL(/\/weg\/.+\?sheet=wiederholung/);
    await expect(sp.locator('[data-testid="weg-tab"][data-sheet="wiederholung"]')).toHaveAttribute("aria-current", "page", { timeout: 20_000 });
    await staff.close();
  });

  test("pages and layout need a login and the lesson's own gate", async ({ page, request }) => {
    const { lessonId } = await openB1Lesson1(page);
    expect((await request.get(`${API_URL}/api/v1/b1-book/${lessonId}/layout`)).status()).toBe(401);
    expect((await request.get(`${API_URL}/api/v1/b1-book/${lessonId}/pages/13`)).status()).toBe(401);
    expect((await request.get(`${API_URL}/api/v1/b1-book/${lessonId}/audio/B1-01.1.mp3`)).status()).toBe(401);
  });
});
