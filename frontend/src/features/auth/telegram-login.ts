/** Sign-in through the Telegram bot: the site sends the visitor to the bot, the bot sends back a one-time link to /login/telegram. */

import { safeNextPath } from "@/lib/auth-redirect";

export const TELEGRAM_LOGIN_URL = "https://t.me/vizu_academy_bot?start=login";

const NEXT_KEY = "vizu_tg_next";
const NEXT_TTL_MS = 30 * 60 * 1000;

/** The page the visitor wanted survives the trip to Telegram (same browser only). */
export function rememberNextForTelegram(next: string | null): void {
  try {
    if (next) window.localStorage.setItem(NEXT_KEY, JSON.stringify({ next, at: Date.now() }));
    else window.localStorage.removeItem(NEXT_KEY);
  } catch {
    // storage unavailable: the dashboard it is
  }
}

export function takeNextAfterTelegram(): string | null {
  try {
    const raw = window.localStorage.getItem(NEXT_KEY);
    window.localStorage.removeItem(NEXT_KEY);
    if (!raw) return null;
    const stored = JSON.parse(raw) as { next?: string; at?: number };
    if (!stored.at || Date.now() - stored.at > NEXT_TTL_MS) return null;
    return safeNextPath(stored.next);
  } catch {
    return null;
  }
}
