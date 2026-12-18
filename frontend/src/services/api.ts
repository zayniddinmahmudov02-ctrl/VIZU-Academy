import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { loginUrl } from "@/lib/auth-redirect";

import { REQUEST_URL } from "@/src/constants/api";
import { GET_TIMEOUT_MS, isInvalidRefreshTokenStatus, retryDelay } from "@/lib/network";
import {
  getRefreshToken,
  getToken,
  isRemembered,
  removeRefreshToken,
  removeToken,
  saveRefreshToken,
  saveToken,
} from "@/src/lib/token";

declare module "axios" {
  interface AxiosRequestConfig {
    /** repeating this call changes nothing: send it again when no answer arrived */
    safeToRepeat?: boolean;
    networkAttempts?: number;
  }
}

export const api = axios.create({
  baseURL: REQUEST_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = getToken();

  const language =
    typeof window !== "undefined"
      ? localStorage.getItem("vizu-language")
      : "de";

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  config.headers["X-Language"] = language ?? "de";

  // a GET never hangs forever on a dead connection (file downloads keep no limit)
  if (!config.timeout && (config.method ?? "get") === "get" && config.responseType !== "blob" && config.responseType !== "arraybuffer") {
    config.timeout = GET_TIMEOUT_MS;
  }

  return config;
});

// Endpoints where a 401 means "these credentials/tokens were wrong," not
// "the session expired" — attempting a refresh or redirecting would be
// wrong here; the caller's own error handling takes over instead.
const AUTH_ENDPOINTS = ["/auth/login", "/auth/register", "/auth/refresh"];

function isAuthEndpoint(url?: string): boolean {
  if (!url) return false;
  return AUTH_ENDPOINTS.some((endpoint) => url.includes(endpoint));
}

// /users/me is how AuthGuard/AdminGuard/SessionRedirect ask "is anyone
// logged in?" — a 401 here is a normal, expected outcome for any visitor
// who isn't authenticated yet, not a "your session just died" event. Those
// callers already handle it gracefully via useCurrentUser()'s `error`
// state + a clean client-side router.replace("/login"). If this endpoint
// also triggered the hard `window.location.href` redirect below, every
// unauthenticated visit to /login itself would: fetch /users/me -> 401 ->
// hard-reload to /login -> fetch /users/me again -> 401 -> reload again,
// forever. That was the exact cause of the reported infinite reload loop.
// Refresh is still attempted (so a merely-expired-but-refreshable session
// recovers transparently) — only the hard redirect-on-failure is skipped.
const SILENT_REDIRECT_ENDPOINTS = ["/users/me"];

function isSilentRedirectEndpoint(url?: string): boolean {
  if (!url) return false;
  return SILENT_REDIRECT_ENDPOINTS.some((endpoint) => url.includes(endpoint));
}

// Mandatory phone verification: the backend answers every non-exempt call of an
// unverified account with 403 PHONE_VERIFICATION_REQUIRED. Send the browser to the
// verification page once; on that page (and the auth pages) nothing is redirected,
// so there is no loop. The guards do the same from the /users/me flag.
const VERIFY_PATH = "/verify-phone";

function isVerificationRequired(error: AxiosError): boolean {
  if (error.response?.status !== 403) return false;
  const data = error.response.data as { code?: string; message?: string } | undefined;
  return data?.code === "PHONE_VERIFICATION_REQUIRED" || data?.message === "PHONE_VERIFICATION_REQUIRED";
}

function redirectToVerification() {
  if (typeof window === "undefined") return;
  const path = window.location.pathname;
  if (path === VERIFY_PATH || path === "/login" || path === "/register") return;
  window.location.href = VERIFY_PATH;
}

function redirectToLogin() {
  removeToken();
  removeRefreshToken();
  if (typeof window !== "undefined" && window.location.pathname !== "/login") {
    window.location.href = loginUrl();
  }
}

// Multiple requests can 401 at nearly the same moment (e.g. a page firing
// several queries at once) — this makes sure they all wait on one shared
// refresh call instead of each racing to redeem the same refresh token.
let refreshPromise: Promise<string | null> | null = null;

export async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();

  if (!refreshToken) {
    return null;
  }

  if (!refreshPromise) {
    refreshPromise = axios
      .post<{ access_token: string; refresh_token: string }>(
        `${REQUEST_URL}/api/v1/auth/refresh`,
        { refresh_token: refreshToken },
      )
      .then((response) => {
        const remember = isRemembered();
        saveToken(response.data.access_token, remember);
        saveRefreshToken(response.data.refresh_token, remember);
        return response.data.access_token;
      })
      .catch((error: unknown) => {
        if (axios.isAxiosError(error) && isInvalidRefreshTokenStatus(error.response?.status)) {
          return null;
        }
        throw error;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retried?: boolean })
      | undefined;

    if (isVerificationRequired(error)) {
      redirectToVerification();
      return Promise.reject(error);
    }

    const wait = retryDelay(error);
    if (originalRequest && wait !== null) {
      originalRequest.networkAttempts = (originalRequest.networkAttempts ?? 0) + 1;
      await new Promise((resolve) => setTimeout(resolve, wait));
      return api(originalRequest);
    }

    if (
      error.response?.status !== 401 ||
      !originalRequest ||
      originalRequest._retried ||
      isAuthEndpoint(originalRequest.url)
    ) {
      return Promise.reject(error);
    }

    originalRequest._retried = true;

    const newAccessToken = await refreshAccessToken();

    if (!newAccessToken) {
      if (!isSilentRedirectEndpoint(originalRequest.url)) {
        redirectToLogin();
      }
      return Promise.reject(error);
    }

    originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
    return api(originalRequest);
  },
);
