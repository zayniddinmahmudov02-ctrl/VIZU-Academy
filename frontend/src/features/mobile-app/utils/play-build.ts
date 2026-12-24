/** Google Play build (user agent `VIZU-Play`): Play's Payments policy requires Google Play Billing for digital goods sold inside an app and forbids
 * steering users to another payment method there (docs/VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md, option P1). The Play build is therefore consumption
 * only: every purchase entry point (prices, buy buttons, checkout, receipt upload, VC packages / Coin Shop) is hidden for EVERY user of that build.
 * Students buy on the website (card payment there, unchanged) and then log in; what they own works in the app. The website and the APK are untouched. */

/** Pages of the purchase / VC-shop flows that do not exist in the Play build (the first path segment). */
const HIDDEN_ROOTS = ["purchases", "vizu-pay", "angebote", "coin-shop", "wallet", "my-products"];

/** Texts that mention buying are swapped for a neutral "closed" text in the Play build (t("key") -> t(replacement)). */
export const PLAY_TEXT_REPLACEMENTS: Record<string, string> = {
  "medien.lockedNote": "weg.playLocked",
  "medien.paid": "weg.playLocked",
  "medien.err.PURCHASE_REQUIRED": "weg.playLocked",
  "hub.status.PURCHASE_REQUIRED": "hub.status.LOCKED",
  "hub.onlineDesc": "weg.playOnlineDesc",
};

export function isPlayHiddenPath(path: string | null | undefined): boolean {
  const root = (path ?? "").split(/[?#]/)[0].split("/").filter(Boolean)[0];
  return !!root && HIDDEN_ROOTS.includes(root);
}
