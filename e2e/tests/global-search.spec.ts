import { expect, test, type Page } from "@playwright/test";

import { API_URL, PASSWORD, apiToken, createStudent, loginViaForm } from "./helpers";

// The student panel's header search (2026-11-29): pages, courses and lessons, dictionary, library, films, music and teachers,
// all through the existing student endpoints. Local stack only (songs and books come from the long-lived E2E database).

test.use({ serviceWorkers: "block" });

async function login(page: Page) {
  const email = await createStudent();
  await loginViaForm(page, email, PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
  await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 })));
  await page.reload();
  await expect(page.getByTestId("hub-card")).toHaveCount(12);
  return email;
}

const field = (page: Page) => page.getByTestId("global-search");
const panel = (page: Page) => page.getByTestId("global-search-panel");
const options = (page: Page, group: string) => page.locator(`[data-testid="global-search-option"][data-group="${group}"]`);

/** On the narrowest phones the field is an icon: its label is pressed. */
async function open(page: Page, text: string) {
  await field(page).locator("xpath=..").click();
  await expect(field(page)).toBeFocused();
  await field(page).fill(text);
  await expect(panel(page)).toBeVisible();
}

async function fits(page: Page) {
  const box = (await panel(page).boundingBox())!;
  expect(box.x).toBeGreaterThanOrEqual(0);
  expect(box.x + box.width).toBeLessThanOrEqual(page.viewportSize()!.width + 1);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
}

test("pages and levels: any language, keyboard, Escape, empty result", async ({ page }) => {
  await login(page);

  await open(page, "s");
  await expect(options(page, "sections").first()).toBeVisible();
  await open(page, "kutubxona");
  await expect(options(page, "sections")).toHaveCount(1);
  await fits(page);
  await open(page, "Zertifikate"); // German word, Uzbek interface
  await expect(options(page, "sections").first()).toHaveText("Sertifikatlar");
  await expect(options(page, "sections").first()).toHaveAttribute("aria-selected", "true");
  await field(page).press("Enter");
  await expect(page).toHaveURL(/\/certificates$/);
  await expect(panel(page)).toBeHidden();
  await expect(field(page)).toHaveValue("");

  await open(page, "a2");
  await expect(options(page, "courses").first()).toHaveAttribute("href", "/kurse/A2");
  await options(page, "courses").first().click();
  await expect(page).toHaveURL(/\/kurse\/A2$/);

  await open(page, "qzxqzxqz");
  await expect(page.getByTestId("global-search-empty")).toContainText("qzxqzxqz");
  await field(page).press("Escape");
  await expect(panel(page)).toBeHidden();
  await expect(field(page)).not.toBeFocused();

  // arrows move the highlight and wrap around
  await open(page, "kurs");
  await expect(page.getByTestId("global-search-loading")).toBeHidden({ timeout: 20_000 });
  const all = page.getByTestId("global-search-option");
  await field(page).press("ArrowUp");
  await expect(all.last()).toHaveAttribute("aria-selected", "true");
  await field(page).press("ArrowDown");
  await expect(all.first()).toHaveAttribute("aria-selected", "true");
});

test("dictionary word: opens its card, can be picked again after typing", async ({ page }) => {
  await login(page);
  await open(page, "Haus");
  const word = options(page, "words").first();
  await expect(word).toBeVisible({ timeout: 20_000 });
  await fits(page);
  await page.screenshot({ path: "test-results/global-search.png" });
  const href = (await word.getAttribute("href"))!;
  const lemma = new URL(href, "http://x").searchParams.get("q")!;
  await word.click();
  await expect(page).toHaveURL(/\/woerterbuch\?q=/);
  await expect(page.getByTestId("wb-search")).toHaveValue(lemma);
  await expect(page.getByTestId("word-card")).toContainText(lemma);

  // typing in the page clears the address; the same result then works a second time, also from another tab of the page
  await page.getByTestId("wb-search").fill("Baum");
  await expect(page).toHaveURL(/\/woerterbuch$/);
  await page.getByTestId("wb-tab-random").click();
  await open(page, "Haus");
  await page.locator(`[data-testid="global-search-option"][href="${href}"]`).click();
  await expect(page.getByTestId("wb-search")).toHaveValue(lemma);
  await expect(page.getByTestId("word-card")).toContainText(lemma);
});

test("a song and a book from the library", async ({ page }) => {
  const email = await login(page);
  const token = await apiToken(email, PASSWORD);
  const first = async (kind: string) => (await (await fetch(`${API_URL}/api/v1/medien/${kind}?page_size=1`, {
    headers: { Authorization: `Bearer ${token}` },
  })).json()).items?.[0] as { id: string; title: string } | undefined;
  const [song, book] = [await first("songs"), await first("books")];
  expect(song && book, "the E2E database has at least one published song and book (medien specs)").toBeTruthy();

  await open(page, song!.title.slice(0, 80));
  await expect(options(page, "songs").first()).toBeVisible({ timeout: 20_000 });
  await options(page, "songs").first().click();
  await expect(page).toHaveURL(/\/medien\/musik\?q=/);
  await expect(page.getByTestId("song-search")).not.toHaveValue("");
  await expect(page.getByTestId("songs-all")).toContainText(await page.getByTestId("song-search").inputValue());

  await open(page, book!.title.slice(0, 80));
  const hit = options(page, "books").first();
  await expect(hit).toBeVisible({ timeout: 20_000 });
  const target = (await hit.getAttribute("href"))!;
  await hit.click();
  await expect(page).toHaveURL(new RegExp(`${target}$`));
});

test("one failing source does not hide the others", async ({ page }) => {
  await page.route("**/api/v1/medien/films**", (route) => route.fulfill({ status: 500, body: "{}" }));
  await login(page);
  await open(page, "Haus");
  await expect(page.getByTestId("global-search-error")).toBeVisible({ timeout: 20_000 });
  await expect(options(page, "words").first()).toBeVisible();
});
