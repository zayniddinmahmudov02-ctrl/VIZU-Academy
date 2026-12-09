/** Pure helpers of the results section (unit-tested in tests/unit/results-format.test.mjs). */

/** 12345 -> "12 345" (thin grouping with a no-break space, the same in every language). Never negative, never NaN. */
export function formatCount(value: number): string {
  const safe = Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0;
  return String(safe).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}

/** Count-up value at `progress` (0..1) with an ease-out curve; the end value is exact, never above the target. */
export function countUpValue(target: number, progress: number): number {
  const safeTarget = Number.isFinite(target) ? Math.max(0, Math.round(target)) : 0;
  if (progress >= 1) return safeTarget;
  if (progress <= 0) return 0;
  const eased = 1 - Math.pow(1 - progress, 3);
  return Math.min(safeTarget, Math.floor(safeTarget * eased));
}

/** "09.12.2026 14:05" in the browser's local time; "" for an unreadable value. */
export function formatUpdated(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${date.getFullYear()} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}
