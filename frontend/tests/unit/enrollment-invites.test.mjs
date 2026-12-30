// node --test tests/unit — course payments, video invitation links and the Uzbek-only sign-in pages (2026-11-29)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { isAuthPage, safeNextPath } from "../../src/lib/auth-redirect.ts";
import { INVITE_ERROR_CODES, inviteErrorKey, inviteUrl, telegramShareUrl, whatsappShareUrl } from "../../src/features/video-rooms/invitation-utils.ts";
import { videoInviteTranslations } from "../../src/lib/i18n/video-invite-translations.ts";
import { part12 } from "../../src/lib/i18n/extra/part12.ts";

const placeholders = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");
const read = (p) => readFileSync(new URL(`../../src/${p}`, import.meta.url), "utf8");

test("only the sign-in pages are Uzbek-only", () => {
  for (const p of ["/login", "/register", "/forgot-password", "/reset-password"]) assert.ok(isAuthPage(p), p);
  for (const p of ["/", "/dashboard", "/loginx", "/video-invite/abc", null, undefined]) assert.ok(!isAuthPage(p), String(p));
});

test("an invitation page survives the login redirect (?next=)", () => {
  assert.equal(safeNextPath(encodeURIComponent("/video-invite/AbC-_123")), "/video-invite/AbC-_123");
  assert.equal(safeNextPath("%2F%2Fevil.example"), null);
});

test("sign-in pages have no language switcher and carry the next page to registration", () => {
  for (const f of ["login-card", "register-card", "forgot-password-card"]) assert.doesNotMatch(read(`features/auth/components/${f}.tsx`), /LanguageSwitcher/);
  assert.match(read("features/auth/components/register-form.tsx"), /next \?\? "\/dashboard"/);
  // the way to /register is the switch above the form; it keeps ?next= (2026-12-30)
  assert.match(read("features/auth/components/login-card.tsx"), /<AuthTabs active="login"/);
  assert.match(read("features/auth/components/auth-tabs.tsx"), /useWithNext\("\/register"\)/);
});

test("the owner's Uzbek sign-in texts", () => {
  const t = read("lib/i18n/translations.ts");
  for (const uz of ["Tizimga kirish", "Telefon raqami yoki elektron pochta", "Parolni unutdingizmi?", "Hisobingiz yo'qmi?", "Ro'yxatdan o'tish", "Parolni tasdiqlash",
    "Hisob yaratish", "Hisobingiz bormi?", "Parollar bir-biriga mos kelmaydi.", "Barcha majburiy maydonlarni to'ldiring.",
    "Internet bilan bog'lanishda xatolik yuz berdi.", "Ism", "Familiya"]) {
    assert.ok(t.includes(`uz: "${uz}"`), uz);
  }
});

test("share links encode the invitation", () => {
  const url = inviteUrl("/video-invite/a_b-c", "https://vizu-deutsch.com/");
  assert.equal(url, "https://vizu-deutsch.com/video-invite/a_b-c");
  assert.equal(telegramShareUrl(url, "Dars: B1 & C1"),
    "https://t.me/share/url?url=https%3A%2F%2Fvizu-deutsch.com%2Fvideo-invite%2Fa_b-c&text=Dars%3A%20B1%20%26%20C1");
  assert.ok(whatsappShareUrl(url, "Dars").startsWith("https://wa.me/?text=Dars%20https%3A"));
});

test("every invitation text exists in uz, de, en and ru with the same placeholders, and every error code has one", () => {
  for (const [key, { de, uz }] of Object.entries(videoInviteTranslations)) {
    const [en, ru] = part12.videoInvite[key] ?? [];
    assert.ok(de && uz && en && ru, key);
    assert.equal(new Set([de, uz, en, ru].map(placeholders)).size, 1, `placeholders differ: ${key}`);
  }
  for (const code of INVITE_ERROR_CODES) assert.ok(videoInviteTranslations[`err_${code}`], code);
  for (const status of ["ACTIVE", "EXPIRED", "REVOKED", "FULL", "LESSON_ENDED", "UNAVAILABLE"]) assert.ok(videoInviteTranslations[`status_${status}`]);
  assert.equal(inviteErrorKey({ response: { data: { message: "INVITATION_REVOKED" } } }), "videoInvite.err_INVITATION_REVOKED");
  assert.equal(inviteErrorKey({ response: { data: { message: "something else" } } }), "videoInvite.err_generic");
});

test("payment states of the student: five labels, in all four languages", () => {
  const level = read("features/lms/level-status.ts");
  assert.match(level, /orderStatus === "APPROVED"\) return "PAID"/);
  const t = read("lib/i18n/translations.ts");
  const p3 = read("lib/i18n/extra/part3.ts");
  const p5 = read("lib/i18n/extra/part5.ts");
  for (const s of ["PENDING", "PAID", "FAILED", "CANCELLED", "REFUNDED"]) {
    assert.ok(t.includes(`state${s}:`) && t.includes(`pay${s}:`), s);
    assert.ok(p3.includes(`state${s}:`) && p5.includes(`pay${s}:`), s);
  }
});
