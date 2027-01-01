// VIZU Academy service worker.
//
// Caching policy (see registration in
// src/components/pwa/service-worker-registration.tsx and the security
// notes below):
//
//   NEVER CACHED, network-only, no fallback at all — every API request
//   (auth, payments, admin data, groups, lessons, progress, exams,
//   results, and student/teacher information). API responses must always
//   come from the origin and are never written to Cache Storage.
//
//   CACHE-FIRST — same-origin static build assets (_next/static/*),
//   local icons/fonts, and the manifest. These are content-hashed or
//   effectively immutable, so serving from cache first is safe and
//   fast; falls back to network if not yet cached.
//
//   Navigation (HTML page) requests: network-first; on failure, serves
//   the cached /offline page instead of a raw browser error.
//
//   CONNECTION RETRIES — static assets and pages that fail at the network
//   level are fetched again (a fresh connection) a few times before the
//   failure is shown. Some networks and antivirus HTTPS scanners break a
//   share of HTTP/2 requests (measured: about every second one on such a
//   PC); the page then stayed half loaded and unstyled. HTTP error
//   statuses are never retried, API requests are not touched here.
//
// Nothing here ever inspects, stores, or forwards a JWT/auth token —
// tokens live in localStorage/sessionStorage, which a service worker
// has no access to at all; this file only ever deals with HTTP
// response bodies for the URLs listed above.

// v5 (2026-12-16): remove network-fallback caching for all dynamic API
// responses and make static cache-miss fetches fail safely. The activate
// handler deletes every cache not named here, purging old runtime caches.
const STATIC_CACHE = "vizu-static-v5";
const OFFLINE_URL = "/offline";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(STATIC_CACHE)
      .then((cache) => cache.add(OFFLINE_URL))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key !== STATIC_CACHE)
            .map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

// Logout compatibility message. Dynamic API data has never been cached
// after this version, and old runtime caches are deleted on activation.
self.addEventListener("message", (event) => {
  if (event.data?.type === "CLEAR_RUNTIME_CACHE") {
    event.waitUntil(
      caches
        .keys()
        .then((keys) =>
          Promise.all(
            keys
              .filter((key) => key !== STATIC_CACHE)
              .map((key) => caches.delete(key)),
          ),
        ),
    );
  }
});

// Web Push: the daily study reminders (backend services/reminders) and the Super Admin's "new payment" messages
// (services/vizu_pay/admin_alerts). Every push shows a notification (the browser requires it); a tap opens one of our
// own pages — an open window with work in it is never navigated away.
const REMINDER_PAGES = /^\/(erinnerung\/(kurs|wortschatz|media)|settings(#eslatmalar)?|admin\/payments(\?tab=(new-buyers|book-payments))?|admin\/economy)$/;

function reminderPath(value) {
  return typeof value === "string" && REMINDER_PAGES.test(value) ? value : "/erinnerung/kurs";
}

self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = (event.data && event.data.json()) || {};
  } catch {
    data = {};
  }
  event.waitUntil(
    self.registration.showNotification(data.title || "VIZU DEUTSCH", {
      body: data.body || "",
      icon: data.icon || "/reminders/kurs.png",
      image: data.image,
      badge: data.badge || "/reminders/badge.png",
      tag: data.tag || "vizu-reminder",
      renotify: true,
      data: { url: reminderPath(data.url) },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const target = new URL(reminderPath(event.notification.data && event.notification.data.url), self.location.origin).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const open = windows.find((client) => client.url === target);
      return open ? open.focus() : self.clients.openWindow(target);
    }),
  );
});

// Pauses (ms) before each further attempt of a request that failed at the
// network level: an immediate retry first (the dead connection is already
// dropped), then growing waits.
const RETRY_DELAYS = [0, 250, 700, 1500];

// GET only (a request body could not be re-sent); resolves with the first
// response the network gives, rejects with the last network error.
async function fetchWithRetry(request) {
  let lastError;
  for (const delay of RETRY_DELAYS) {
    if (delay > 0) await new Promise((resolve) => setTimeout(resolve, delay));
    try {
      return await fetch(request);
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError;
}

function isStaticAsset(url) {
  return (
    url.origin === self.location.origin &&
    (url.pathname.startsWith("/_next/static/") ||
      url.pathname.startsWith("/branding/") ||
      url.pathname.startsWith("/fonts/") ||
      url.pathname === "/manifest.webmanifest" ||
      url.pathname === "/favicon.ico" ||
      url.pathname === "/favicon.png")
  );
}

function isApiRequest(url) {
  return url.pathname.startsWith("/api/v1/") || url.pathname.startsWith("/api/");
}

// A Range request (browser seeking/streaming video or audio) always
// gets a 206 Partial Content response — and Cache Storage's `put()`
// throws synchronously for any 206 response ("Partial response (status
// code 206) is unsupported"), regardless of which cache logic called
// it. Checked on the *request* (not just the response) so a range
// request never even attempts the cache-read/cache-write dance below —
// media playback/seeking always goes straight to the network,
// untouched, exactly like a non-GET mutation.
function isRangeRequest(request) {
  return request.headers.has("range");
}

// The only response ever safe to store: a real, complete, successful
// GET response. This excludes 206 (see above), every 4xx/5xx error
// (response.ok alone is NOT enough — 206 is also `ok`), and opaque
// cross-origin responses (status is always 0 for those).
function isCacheableResponse(response) {
  return !!response && response.status === 200;
}

// cache.put() can still fail for other reasons (quota exceeded, a
// browser-specific edge case) — never let that become an unhandled
// promise rejection, and never let it block the real network response
// the page is waiting on (the caller already has `response` and
// returns it regardless of how this settles).
async function safeCachePut(cacheName, request, response) {
  try {
    const cache = await caches.open(cacheName);
    await cache.put(request, response);
  } catch (error) {
    console.warn("[PWA] Could not cache a static asset:", error);
  }
}

async function cacheFirst(request) {
  let cached;
  try {
    cached = await caches.match(request);
  } catch (error) {
    console.warn("[PWA] Could not read the static asset cache:", error);
  }
  if (cached) return cached;
  try {
    const response = await fetchWithRetry(request);
    if (!isRangeRequest(request) && isCacheableResponse(response)) {
      safeCachePut(STATIC_CACHE, request, response.clone());
    }
    return response;
  } catch {
    return Response.error();
  }
}

async function offlineFallback() {
  try {
    const response = await caches.match(OFFLINE_URL);
    if (response) return response;
  } catch (error) {
    console.error("[PWA] Could not read the offline fallback:", error);
  }
  return Response.error();
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET" && request.method !== "HEAD") {
    // Never intercept/cache mutations (POST/PUT/PATCH/DELETE) at all —
    // straight to network, untouched.
    return;
  }

  const url = new URL(request.url);

  // Media Range requests (video/audio seeking/streaming) are their own
  // category, distinct from a plain API GET — always straight to the
  // network, never cached (see isRangeRequest's docstring above), same
  // treatment as a mutation. Checked before the never-cache/static/API
  // branches below since a Range request can otherwise match any of
  // them (e.g. a video served from an /api/v1/... endpoint).
  if (isRangeRequest(request)) {
    return;
  }

  if (isStaticAsset(url)) {
    event.respondWith(cacheFirst(request));
    return;
  }

  // Every dynamic API request bypasses Cache Storage and offline fallback.
  // It remains subject to the browser/network request and returns its real
  // HTTP status or network error to the page.
  if (isApiRequest(url)) {
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(fetchWithRetry(request).catch(() => offlineFallback()));
  }
  // Everything else (e.g. cross-origin third-party requests) is left
  // completely alone — no respondWith(), default browser handling.
});
