import { coinErrorCode } from "@/features/coin/services/coin-service";

/** 12345 -> "12 345" (a thin, stable thousands separator; no locale surprises between browsers). */
export function fmt(n: number | string): string {
  const value = typeof n === "string" ? Number(n) : n;
  if (!Number.isFinite(value)) return String(n);
  const [int, dec] = Math.abs(value).toFixed(Number.isInteger(value) ? 0 : 2).split(".");
  return (value < 0 ? "−" : "") + int.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (dec ? `.${dec}` : "");
}

export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

/** The student-facing text of a failed request: the translated server code, or the generic text. */
export function coinMessage(t: (path: string) => string, err: unknown): string {
  const key = `coin.err.${coinErrorCode(err)}`;
  const text = t(key);
  return text === key ? t("coin.err.GENERIC") : text;
}
