import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, createStudent, loginViaForm } from "./helpers";

// The read-along audio book against the local stack: the blue mark runs over the words while the audio plays, the page turns with the voice and a
// tap on a word plays from there. The book is created through the admin API; its sync file is written into the local private storage (on the
// server the bulk import writes it) and everything is removed again.
const TAG = `RA${Date.now().toString(36)}`;
const STORAGE = path.resolve(__dirname, "../../backend/app/protected_storage/medien/readalong");

/** Two pages with one line of text each. */
function pdf(): Buffer {
  const texts = ["Eins zwei drei", "Vier fünf sechs"];
  const objs = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R 5 0 R]/Count 2>>"];
  texts.forEach((text, i) => {
    const stream = `BT /F1 24 Tf 40 400 Td (${text}) Tj ET`;
    objs.push(`<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 500]/Contents ${4 + i * 2} 0 R/Resources<</Font<</F1 7 0 R>>>>>>`, `<</Length ${stream.length}>>\nstream\n${stream}\nendstream`);
  });
  objs.push("<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>");
  let out = "%PDF-1.4\n";
  const offsets: number[] = [];
  objs.forEach((o, i) => { offsets.push(out.length); out += `${i + 1} 0 obj\n${o}\nendobj\n`; });
  const xref = out.length;
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${offsets.map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")}trailer\n<</Size ${objs.length + 1}/Root 1 0 R>>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(out, "latin1");
}

/** 12 s of silence, 8 kHz mono 16-bit. */
function wav(seconds = 12): Buffer {
  const data = Buffer.alloc(16000 * seconds);
  const head = Buffer.alloc(44);
  head.write("RIFF", 0);
  head.writeUInt32LE(36 + data.length, 4);
  head.write("WAVEfmt ", 8);
  head.writeUInt32LE(16, 16);
  head.writeUInt16LE(1, 20);
  head.writeUInt16LE(1, 22);
  head.writeUInt32LE(8000, 24);
  head.writeUInt32LE(16000, 28);
  head.writeUInt16LE(2, 32);
  head.writeUInt16LE(16, 34);
  head.write("data", 36);
  head.writeUInt32LE(data.length, 40);
  return Buffer.concat([head, data]);
}

/** word boxes of the two lines in 1/10000 of the 300×500 pages (baseline at y = 400 from the bottom) */
const word = (page: number, line: number, x: number, startMs: number) => [page, line, x, 1640, 1600, 480, startMs, startMs + 900];
const SYNC = {
  version: 1, duration_ms: 12000,
  words: [word(1, 1, 1300, 0), word(1, 1, 3100, 1000), word(1, 1, 5000, 2000), word(2, 2, 1300, 6000), word(2, 2, 3100, 7000), word(2, 2, 5000, 8000)],
  chapters: [{ title: "Kapitel 1", start_ms: 0, page: 1 }, { title: "Kapitel 2", start_ms: 6000, page: 2 }],
};

async function adminToken() {
  const res = await fetch(`${API_URL}/api/v1/auth/login`, { method: "POST", headers: { "Content-Type": "application/json", "X-Forwarded-For": `10.96.${Math.floor(Math.random() * 250)}.${Math.floor(Math.random() * 250)}` }, body: JSON.stringify({ email: ADMIN.email, password: ADMIN.password }) });
  expect(res.status).toBe(200);
  return (await res.json()).access_token as string;
}
async function admin(bearer: string, method: string, url: string, body?: FormData | object) {
  const form = body instanceof FormData;
  const res = await fetch(`${API_URL}/api/v1/admin/medien${url}`, {
    method, headers: { Authorization: `Bearer ${bearer}`, ...(body && !form ? { "Content-Type": "application/json" } : {}) },
    body: form ? body : body ? JSON.stringify(body) : undefined,
  });
  expect(res.ok, `${method} ${url} ${res.status} ${await res.clone().text()}`).toBeTruthy();
  return res.status === 204 ? null : res.json();
}
const upload = (bytes: Buffer, name: string, type: string) => {
  const form = new FormData();
  form.append("file", new Blob([new Uint8Array(bytes)], { type }), name);
  return form;
};
const at = (page: Page) => page.getByTestId("readalong-audio").evaluate((a: HTMLAudioElement) => a.currentTime);

test.describe.serial("Bibliothek: read-along audio book", () => {
  let student = "";
  let bookId = "";
  test.beforeAll(async () => {
    student = await createStudent();
    const bearer = await adminToken();
    bookId = (await admin(bearer, "POST", "/books", { title: `${TAG} Hörbuch`, language: "de", level: "A2", status: "PUBLISHED" })).id;
    await admin(bearer, "POST", `/books/${bookId}/file`, upload(pdf(), "b.pdf", "application/pdf"));
    const track = await admin(bearer, "POST", `/books/${bookId}/tracks`, upload(wav(), "Ganzes Buch.wav", "audio/wav"));
    mkdirSync(STORAGE, { recursive: true });
    writeFileSync(path.join(STORAGE, `${bookId}.json`), JSON.stringify({ ...SYNC, track_id: track.id }));
  });
  test.afterAll(async () => {
    if (bookId) await admin(await adminToken(), "DELETE", `/books/${bookId}`);
  });

  test("the mark follows the audio, the page turns and a tap plays from the word", async ({ page }) => {
    await loginViaForm(page, student, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "de" }, version: 0 })));
    await page.goto(`/medien/bibliothek/${bookId}`);
    await expect(page.getByTestId("book-audio-track")).toHaveCount(0); // the audio is inside the book
    await page.getByTestId("book-readalong").click();
    const reader = page.getByTestId("readalong-reader");
    await expect(reader.getByTestId("readalong-page")).toHaveText("1 / 2", { timeout: 20_000 });
    await expect.poll(() => at(page), { timeout: 20_000 }).toBeGreaterThan(0.3); // started by itself
    await expect(reader.getByTestId("reader-page-view").locator("> div[aria-hidden]")).toBeHidden(); // the page is drawn while the audio runs
    const word_ = reader.getByTestId("readalong-word");
    await expect(word_).toBeVisible();
    const first = (await word_.boundingBox())!;
    await expect.poll(async () => (await word_.boundingBox())!.x, { timeout: 8_000 }).toBeGreaterThan(first.x + first.width); // it moved on
    await expect(reader.getByTestId("readalong-line")).toHaveCSS("mix-blend-mode", "lighten"); // karaoke: the letters themselves turn blue
    await expect(reader.getByTestId("readalong-page")).toHaveText("2 / 2", { timeout: 15_000 }); // with the voice

    await reader.getByTestId("readalong-play").click(); // pause
    await reader.getByTestId("readalong-chapter").selectOption("0");
    await expect(reader.getByTestId("readalong-page")).toHaveText("1 / 2");
    const sheet = (await reader.getByTestId("reader-page-view").boundingBox())!;
    await page.mouse.click(sheet.x + sheet.width * 0.55, sheet.y + sheet.height * 0.188); // the third word
    await expect.poll(() => at(page)).toBeGreaterThan(1.9);
    await expect.poll(() => at(page)).toBeLessThan(5);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
    if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/readalong-${test.info().project.name}.png` });
    await reader.getByTestId("readalong-close").click();
    await expect(reader).toHaveCount(0);
  });
});
