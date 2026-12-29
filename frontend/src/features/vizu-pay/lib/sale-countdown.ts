/** Countdown of a time-limited offer: whole days and HH:MM:SS of the time left (never negative). */
export function countdown(msLeft: number): { days: number; clock: string } {
  const s = Math.max(0, Math.floor(msLeft / 1000));
  const pad = (n: number) => String(n).padStart(2, "0");
  return { days: Math.floor(s / 86400), clock: `${pad(Math.floor(s / 3600) % 24)}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}` };
}

/** "01.01.2027, 23:59": the last minute the offer is valid, in Tashkent time. `endsAt` is the server's first moment without it. */
export function lastMinute(endsAt: string): string {
  const d = new Date(Date.parse(endsAt) - 1000);
  if (Number.isNaN(d.getTime())) return "";
  return new Intl.DateTimeFormat("de-DE", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Tashkent" }).format(d);
}
