import { REQUEST_URL } from "@/constants/api";
import { loginUrl } from "@/lib/auth-redirect";
import { isInvalidRefreshTokenStatus } from "@/lib/network";
import {
  getRefreshToken,
  getToken,
  isRemembered,
  removeRefreshToken,
  removeToken,
  saveRefreshToken,
  saveToken,
} from "@/src/lib/token";

function redirectToLogin() {
  removeToken();
  removeRefreshToken();
  if (typeof window !== "undefined" && window.location.pathname !== "/login") {
    window.location.href = loginUrl();
  }
}

// Shared across concurrent 401s so only one refresh call is ever in flight
// at a time — mirrors the same guard in services/api.ts.
let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();

  if (!refreshToken) {
    return null;
  }

  if (!refreshPromise) {
    refreshPromise = fetch(`${REQUEST_URL}/api/v1/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    })
      .then(async (response) => {
        if (isInvalidRefreshTokenStatus(response.status)) return null;
        if (!response.ok) {
          let data: unknown = null;
          try {
            data = await response.json();
          } catch {
            // A non-JSON error body still carries a useful HTTP status.
          }
          throw new ApiError(response.status, data, response.headers.get("x-request-id"));
        }
        const data = await response.json();
        const remember = isRemembered();
        saveToken(data.access_token, remember);
        saveRefreshToken(data.refresh_token, remember);
        return data.access_token as string;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

// Preserves the HTTP status and parsed body (e.g. {message: "PREMIUM_REQUIRED"})
// instead of collapsing every failure into a generic "API Error: 403" —
// callers that care (e.g. the lesson player showing a Premium-required
// state) can check err.status/err.data; everything else still just sees
// a normal Error via the message.
export class ApiError extends Error {
  status: number;
  data: unknown;
  /** Backend X-Request-ID of the failed response — the same id is in the
   * backend log line of an unhandled error (journalctl -u vizu-backend). */
  requestId: string | null;

  constructor(status: number, data: unknown, requestId: string | null = null) {
    super(requestId ? `API Error: ${status} (request ${requestId})` : `API Error: ${status}`);
    this.status = status;
    this.data = data;
    this.requestId = requestId;
  }
}

const AUTH_ENDPOINTS = ["/auth/login", "/auth/register", "/auth/refresh"];

function isAuthEndpoint(endpoint: string): boolean {
  return AUTH_ENDPOINTS.some((path) => endpoint.includes(path));
}

// See the matching guard in services/api.ts — /users/me 401s are a normal
// "nobody's logged in" outcome, not a session-expired event, so a failed
// refresh here must not force a hard redirect (the caller already handles
// it via a clean client-side navigation).
const SILENT_REDIRECT_ENDPOINTS = ["/users/me"];

function isSilentRedirectEndpoint(endpoint: string): boolean {
  return SILENT_REDIRECT_ENDPOINTS.some((path) => endpoint.includes(path));
}

export async function api<T>(
  endpoint: string,
  options?: RequestInit,
  _retried = false,
): Promise<T> {

  const token = getToken();

  const response = await fetch(
    `${REQUEST_URL}${endpoint}`,
    {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options?.headers ?? {}),
      },
    },
  );

  if (response.status === 401 && !_retried && !isAuthEndpoint(endpoint)) {
    const newAccessToken = await refreshAccessToken();

    if (newAccessToken) {
      return api<T>(endpoint, options, true);
    }

    if (!isSilentRedirectEndpoint(endpoint)) {
      redirectToLogin();
    }
  }

  if (!response.ok) {
    let data: unknown = null;
    try {
      data = await response.json();
    } catch {
      // No JSON body (e.g. a plain 404) — data stays null.
    }
    throw new ApiError(response.status, data, response.headers.get("x-request-id"));
  }

  return response.json();

}
