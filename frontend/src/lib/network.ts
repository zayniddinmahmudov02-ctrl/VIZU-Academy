// Pure helpers for the browser's connection to the API (no imports: unit-tested with node --test).

interface PageAddress {
  protocol: string;
  hostname: string;
  origin: string;
}

/** The address API requests of this page go to. The site answers on the bare domain and on www: calling the bare domain from a www
 * page is cross-origin and costs an extra CORS preflight before every request, so a www page uses its own origin. */
export function apiBaseUrl(configured: string, page?: PageAddress): string {
  if (!page) return configured;
  try {
    const api = new URL(configured);
    return !api.port && page.protocol === api.protocol && page.hostname === `www.${api.hostname}` ? page.origin : configured;
  } catch {
    return configured;
  }
}

/** A GET that gets no answer for this long is given up (and sent once more) instead of hanging on a dead connection. */
export const GET_TIMEOUT_MS = 30_000;
const GET_WAITS_MS = [700];
const REPEATABLE_WAITS_MS = [700, 2500];

export function isInvalidRefreshTokenStatus(status?: number): boolean {
  return status === 401;
}

export function refreshFailureResult(error: unknown, status?: number): null {
  if (isInvalidRefreshTokenStatus(status)) return null;
  throw error;
}

interface FailedRequest {
  response?: unknown;
  code?: string;
  config?: { method?: string; safeToRepeat?: boolean; networkAttempts?: number };
}

/** How long to wait before sending a failed request again, or null (= do not). Only when no answer arrived at all (connection dropped,
 * broken HTTP/3, timeout), only for GETs (once) and for calls marked as safe to repeat (twice). */
export function retryDelay(error: FailedRequest): number | null {
  const config = error.config;
  if (!config || error.response || error.code === "ERR_CANCELED") return null;
  const waits = config.safeToRepeat ? REPEATABLE_WAITS_MS : (config.method ?? "get").toLowerCase() === "get" ? GET_WAITS_MS : [];
  return waits[config.networkAttempts ?? 0] ?? null;
}
