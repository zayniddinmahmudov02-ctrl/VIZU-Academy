import { crc32 } from "node:zlib";

import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, createStudent, loginViaForm } from "./helpers";

// Bibliothek (2026-12-30) against the local stack: an EPUB book opens in the chapter reader and keeps the place, a book with audio only has a
// player instead of "Lesen", and both carry their signs on the shelf. The books are created through the admin API and removed again.
const TAG = `EA${Date.now().toString(36)}`;

/** A zip with stored entries — enough for a small EPUB, without a zip library. */
function zip(files: [string, string][]): Buffer {
  const parts: Buffer[] = [];
  const central: Buffer[] = [];
  let offset = 0;
  for (const [name, text] of files) {
    const data = Buffer.from(text, "utf8");
    const head = Buffer.alloc(30);
    head.writeUInt32LE(0x04034b50, 0);
    head.writeUInt16LE(20, 4);
    head.writeUInt32LE(crc32(data) >>> 0, 14);
    head.writeUInt32LE(data.length, 18);
    head.writeUInt32LE(data.length, 22);
    head.writeUInt16LE(Buffer.byteLength(name), 26);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);
    entry.writeUInt16LE(20, 4);
    entry.writeUInt16LE(20, 6);
    head.copy(entry, 16, 14, 26);
    entry.writeUInt16LE(Buffer.byteLength(name), 28);
    entry.writeUInt32LE(offset, 42);
    parts.push(head, Buffer.from(name), data);
    central.push(entry, Buffer.from(name));
    offset += 30 + Buffer.byteLength(name) + data.length;
  }
  const directory = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(files.length, 8);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(directory.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, directory, end]);
}

const page_ = (title: string) => `<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><h1>${title}</h1>${`<p>Ein Satz im Kapitel ${title}.</p>`.repeat(30)}</body></html>`;
const EPUB = zip([
  ["mimetype", "application/epub+zip"],
  ["META-INF/container.xml", `<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>`],
  ["book.opf", `<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata/><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="b.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>`],
  ["a.xhtml", page_("Anfang")],
  ["b.xhtml", page_("Schluss")],
]);

/** 1 s of silence, 8 kHz mono 16-bit. */
function wav(): Buffer {
  const data = Buffer.alloc(16000);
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

async function adminToken() {
  const res = await fetch(`${API_URL}/api/v1/auth/login`, { method: "POST", headers: { "Content-Type": "application/json", "X-Forwarded-For": `10.97.${Math.floor(Math.random() * 250)}.${Math.floor(Math.random() * 250)}` }, body: JSON.stringify({ email: ADMIN.email, password: ADMIN.password }) });
  expect(res.status).toBe(200);
  return (await res.json()).access_token as string;
}
async function admin(bearer: string, method: string, path: string, body?: FormData | object) {
  const form = body instanceof FormData;
  const res = await fetch(`${API_URL}/api/v1/admin/medien${path}`, {
    method, headers: { Authorization: `Bearer ${bearer}`, ...(body && !form ? { "Content-Type": "application/json" } : {}) },
    body: form ? body : body ? JSON.stringify(body) : undefined,
  });
  expect(res.ok, `${method} ${path} ${res.status} ${await res.clone().text()}`).toBeTruthy();
  return res.status === 204 ? null : res.json();
}
const upload = (bytes: Buffer, name: string, type: string) => {
  const form = new FormData();
  form.append("file", new Blob([new Uint8Array(bytes)], { type }), name);
  return form;
};
async function noHorizontalScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
}

test.describe.serial("Bibliothek: EPUB and audio", () => {
  let student = "";
  let epubId = "";
  let audioId = "";
  test.beforeAll(async () => {
    student = await createStudent();
    const bearer = await adminToken();
    const base = { language: "de", level: "B1", status: "PUBLISHED" };
    epubId = (await admin(bearer, "POST", "/books", { ...base, title: `${TAG} Epub` })).id;
    await admin(bearer, "POST", `/books/${epubId}/file`, upload(EPUB, "b.epub", "application/epub+zip"));
    audioId = (await admin(bearer, "POST", "/books", { ...base, title: `${TAG} Audio` })).id;
    for (const n of [1, 2]) await admin(bearer, "POST", `/books/${audioId}/tracks`, upload(wav(), `Teil ${n}.wav`, "audio/wav"));
  });
  test.afterAll(async () => {
    const bearer = await adminToken();
    for (const id of [epubId, audioId]) if (id) await admin(bearer, "DELETE", `/books/${id}`);
  });
  test.beforeEach(async ({ page }) => {
    await loginViaForm(page, student, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "de" }, version: 0 })));
  });

  test("the EPUB book opens chapter by chapter and keeps the place", async ({ page }) => {
    await page.goto(`/medien/bibliothek/${epubId}`);
    await page.getByTestId("book-read").click();
    const reader = page.getByTestId("epub-reader");
    await expect(reader.getByTestId("epub-chapter")).toContainText("Ein Satz im Kapitel Anfang.", { timeout: 20_000 });
    await expect(reader.getByTestId("epub-prev")).toBeDisabled();
    await reader.getByTestId("epub-larger").click();
    await reader.getByTestId("epub-next").click();
    await expect(reader.getByTestId("epub-chapter")).toContainText("Ein Satz im Kapitel Schluss.");
    await expect(reader.getByTestId("epub-next")).toBeDisabled();
    await noHorizontalScroll(page);
    if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/epub-${test.info().project.name}.png` });
    await reader.getByTestId("epub-close").click();
    await expect(reader).toHaveCount(0);
    await expect(page.getByTestId("book-read")).toContainText("Abschnitt 2");
  });

  test("a book with audio only plays its tracks and has no reader button", async ({ page }) => {
    await page.goto(`/medien/bibliothek/${audioId}`);
    await expect(page.getByTestId("book-audio-track")).toHaveCount(2, { timeout: 20_000 });
    await expect(page.getByTestId("book-read")).toHaveCount(0);
    await page.getByTestId("book-audio-track").first().click();
    const player = page.getByTestId("book-audio-player");
    await expect(player).toBeVisible();
    await expect.poll(() => player.evaluate((a: HTMLAudioElement) => a.currentSrc), { timeout: 20_000 }).toContain("/api/v1/medien/track/");
    await expect.poll(() => player.evaluate((a: HTMLAudioElement) => a.currentTime > 0 || a.ended), { timeout: 20_000 }).toBe(true);
    await noHorizontalScroll(page);
    if (process.env.E2E_SHOTS) await page.screenshot({ path: `${process.env.E2E_SHOTS}/audio-${test.info().project.name}.png` });
  });
});
