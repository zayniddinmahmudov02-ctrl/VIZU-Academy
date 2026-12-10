/** Pure helpers of the phone-verification screen (no React, unit-tested in tests/unit/verification-utils.test.mjs). */

export interface CountryCode {
  code: string; // digits without "+"
  label: string;
}

/** Country codes offered next to the phone input; Uzbekistan first (the default). */
export const COUNTRY_CODES: CountryCode[] = [
  { code: "998", label: "UZ +998" },
  { code: "7", label: "RU / KZ +7" },
  { code: "996", label: "KG +996" },
  { code: "992", label: "TJ +992" },
  { code: "993", label: "TM +993" },
  { code: "90", label: "TR +90" },
  { code: "49", label: "DE +49" },
];

/** "+<country><national>" from the selector and the typed national number (spaces, dashes, brackets, a leading 0 and a repeated country
 * code are ignored). Returns null when the result cannot be an E.164 number; the server validates again. */
export function composePhone(countryCode: string, national: string): string | null {
  let digits = (national ?? "").replace(/[^\d+]/g, "");
  if (digits.startsWith("+")) {
    digits = digits.slice(1); // the user typed a full international number: take it as is
    return /^[1-9]\d{7,14}$/.test(digits) ? `+${digits}` : null;
  }
  digits = digits.replace(/^0+/, "");
  if (digits.startsWith(countryCode) && digits.length > countryCode.length + 6) digits = digits.slice(countryCode.length);
  const full = `${countryCode}${digits}`;
  return /^[1-9]\d{7,14}$/.test(full) ? `+${full}` : null;
}

/** Keeps only digits, at most six (the OTP input). */
export function cleanCode(value: string): string {
  return (value ?? "").replace(/\D/g, "").slice(0, 6);
}

/** Whole seconds until `iso` (never negative); 0 when missing or invalid. */
export function secondsUntil(iso: string | null | undefined, now: number): number {
  if (!iso) return 0;
  const target = Date.parse(iso);
  if (Number.isNaN(target)) return 0;
  return Math.max(0, Math.ceil((target - now) / 1000));
}

/** "4:05" for the countdown. */
export function formatCountdown(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

const ERROR_KEYS: Record<string, string> = {
  CODE_INVALID: "verify.errCodeInvalid",
  CODE_EXPIRED: "verify.errCodeExpired",
  RESEND_COOLDOWN: "verify.errCooldown",
  RATE_LIMITED: "verify.errRateLimited",
  TOO_MANY_ATTEMPTS: "verify.errTooManyAttempts",
  PHONE_INVALID: "verify.errPhoneInvalid",
  PHONE_ALREADY_VERIFIED: "verify.errPhoneTaken",
  ALREADY_VERIFIED: "verify.errAlreadyVerified",
  PHONE_MISMATCH_LOGIN: "verify.errMismatchLogin",
  SMS_SEND_FAILED: "verify.errSmsFailed",
  CHANNEL_UNAVAILABLE: "verify.errUnavailable",
  NO_PENDING_CHALLENGE: "verify.errNoPending",
};

/** The API error code of an axios error ({"message": "CODE"}) -> translation key; anything unknown -> the generic message. */
export function verificationErrorKey(error: unknown): string {
  const data = (error as { response?: { data?: { message?: unknown } } })?.response?.data;
  const code = typeof data?.message === "string" ? data.message.split(":")[0].trim() : "";
  return ERROR_KEYS[code] ?? "verify.errGeneric";
}
