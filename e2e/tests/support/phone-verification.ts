import { execFileSync } from "node:child_process";
import { join } from "node:path";

import { expect } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD } from "../helpers";

/** Local-stack helpers for the mandatory phone-verification specs. They need E2E_PYTHON (a Python with psycopg), E2E_DB_URL (the throwaway
 * E2E database) and E2E_SECRET_KEY (that backend's SECRET_KEY, a local test value) — see the header of phone-verification-mandatory.spec.ts. */
export const WEBHOOK_SECRET = process.env.E2E_TELEGRAM_WEBHOOK_SECRET ?? "e2e-webhook-secret";
let counter = 0;

export function pv(command: string, ...args: string[]): Record<string, unknown> {
  const out = execFileSync(process.env.E2E_PYTHON ?? "python", ["-I", join(__dirname, "pv_db.py"), command, ...args], {
    env: { ...process.env, E2E_DB_URL: process.env.E2E_DB_URL ?? "", E2E_SECRET_KEY: process.env.E2E_SECRET_KEY ?? "" },
    encoding: "utf8",
  });
  return JSON.parse(out.trim().split("\n").pop() ?? "{}");
}

/** A unique, valid Uzbek mobile number (+998 9x xxx xx xx). */
export function newPhone(): string {
  counter += 1;
  const tail = String((Date.now() + counter * 7919) % 10_000_000).padStart(7, "0");
  return `+99890${tail}`;
}

function ip(): string {
  counter += 1;
  return `10.91.${counter % 250}.${Math.floor(Math.random() * 250)}`;
}

export async function call(method: string, path: string, bearer: string | null, body?: unknown) {
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method,
    headers: { "Content-Type": "application/json", "X-Forwarded-For": ip(), ...(bearer ? { Authorization: `Bearer ${bearer}` } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { status: res.status, json: (await res.json().catch(() => null)) as Record<string, any> | null };
}

/** Registers an e-mail account with a phone number (the registration contract while verification is mandatory). */
export async function registerAccount(phone: string | null = newPhone()): Promise<string> {
  const email = `pv_${Date.now()}_${counter++}@example.com`;
  const res = await call("POST", "/auth/register", null, {
    full_name: "PV Student",
    identifier: email,
    password: PASSWORD,
    password_confirm: PASSWORD,
    ...(phone ? { phone_number: phone } : {}),
  });
  expect(res.status, JSON.stringify(res.json)).toBe(200);
  return email;
}

export async function login(identifier: string, password = PASSWORD) {
  const res = await call("POST", "/auth/login", null, { identifier, password });
  expect(res.status, JSON.stringify(res.json)).toBe(200);
  return res.json as { access_token: string; refresh_token: string; phone_verified: boolean; phone_verification_required: boolean };
}

/** Verifies the account through the real API with an SMS code (the mock provider delivers nothing; the code is recovered from its stored hash). */
export async function verifyViaSms(email: string, phone: string): Promise<string> {
  const tokens = await login(email);
  const started = await call("POST", "/auth/phone-verification/sms/start", tokens.access_token, { phone });
  expect(started.status, JSON.stringify(started.json)).toBe(200);
  const { code } = pv("otp", email) as { code: string };
  const verified = await call("POST", "/auth/phone-verification/verify", tokens.access_token, { code });
  expect(verified.status, JSON.stringify(verified.json)).toBe(200);
  return tokens.access_token;
}

/** A fully verified student. */
export async function createVerifiedStudent(): Promise<{ email: string; phone: string }> {
  const phone = newPhone();
  const email = await registerAccount(phone);
  await verifyViaSms(email, phone);
  return { email, phone };
}

export async function adminToken(): Promise<string> {
  return (await login(ADMIN.email, ADMIN.password)).access_token;
}

/** Telegram updates as the bot webhook receives them (the real bot / Telegram are never contacted). */
export async function telegramUpdate(update: Record<string, unknown>, secret: string | null = WEBHOOK_SECRET) {
  const res = await fetch(`${API_URL}/telegram/verification-webhook`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...(secret ? { "X-Telegram-Bot-Api-Secret-Token": secret } : {}) },
    body: JSON.stringify(update),
  });
  return res.status;
}

export async function telegramVerify(startParam: string, phoneDigits: string, telegramId: number, contactUserId = telegramId) {
  let n = 0;
  const base = { chat: { id: telegramId, type: "private" }, from: { id: telegramId, is_bot: false } };
  await telegramUpdate({ update_id: ++n, message: { message_id: 1, date: 1, ...base, text: `/start ${startParam}` } });
  return telegramUpdate({
    update_id: ++n,
    message: { message_id: 2, date: 2, ...base, contact: { phone_number: phoneDigits, first_name: "E2E", user_id: contactUserId } },
  });
}

export { ADMIN, API_URL, PASSWORD };
