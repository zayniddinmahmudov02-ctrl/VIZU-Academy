# Proposed Merge Diffs

**Base:** saved production versions at `c1140b7dc5e97440f69df67fb8e511d76c96445f`  
**Target:** `df8f3cca3f6989f741b20a538349ae0c8e1080b1`  
**Comparison:** production → proposal, ignoring line-ending-only changes; helper/test additions compare target → proposal.

## Summary

| File | Proposed change |
| --- | --- |
| `e2e/tests/goethe-a1.spec.ts` | Keep assertions; use target environment-variable selectors with production filenames as defaults. |
| `frontend/next.config.ts` | No semantic change; target is identical to production after CRLF normalization. |
| `frontend/package-lock.json` | Use target lock; no package/version/integrity changes, only optional-platform/dev metadata. |
| `frontend/public/sw.js` | Integrate target’s fail-safe cache/offline error handling; retain network-only API policy. |
| `frontend/scripts/verify-pwa.mjs` | Integrate target PWA/deployment checks; correct the stale lesson-section expectation to current source. |
| `frontend/src/services/api.ts` | Preserve phone verification; reject only explicit refresh HTTP 401 as invalid. |
| `frontend/src/lib/network.ts` | Add a small, unit-testable refresh-failure result helper used by the Axios client. |
| `frontend/tests/unit/network.test.mjs` | Add regression cases for 401, network/timeout, 400/403, and 5xx outcomes. |

The complete source copies are in [`proposed/`](./proposed/). Production originals and their hashes are in [`originals/`](./originals/) and [`SHA256SUMS`](./SHA256SUMS).

## Unified diff

Conflict diffs use the saved production originals; the helper and unit-test additions compare the target baseline with the proposal. The `next.config.ts` diff is intentionally empty after line-ending normalization; the proposal uses the target’s LF form.

```diff

### e2e/tests/goethe-a1.spec.ts: production -> proposed
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/e2e/tests/goethe-a1.spec.ts b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/e2e/tests/goethe-a1.spec.ts
index 07fa0cd..7501a70 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/e2e/tests/goethe-a1.spec.ts
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/e2e/tests/goethe-a1.spec.ts
@@ -59,5 +59,5 @@ test("a student takes Modelltest 1, passes and gets the certificate; the admin s
     const questions = page.getByTestId("exam-question");
     await expect(questions).toHaveCount(12);
-    if (type === "HOEREN") await expect(page.locator('img[src*="ga01-h1.jpg"]')).toBeVisible();
+    if (type === "HOEREN") await expect(page.locator(`img[src*="${process.env.E2E_HOEREN_IMAGE ?? "ga01-h1.jpg"}"]`)).toBeVisible();
     for (const [i, option] of correct(type).entries()) {
       const saved = page.waitForResponse((r) => r.url().includes("/answers") && r.request().method() === "PUT");
@@ -79,5 +79,5 @@ test("a student takes Modelltest 1, passes and gets the certificate; the admin s
   await page.getByTestId("exam-section-SPRECHEN").getByRole("button").click();
   await expect(page.getByTestId("speaking-box")).toHaveCount(3);
-  await expect(page.locator('img[src*="ga01-s3.jpg"]')).toBeVisible();
+  await expect(page.locator(`img[src*="${process.env.E2E_SPRECHEN_IMAGE ?? "ga01-s3.jpg"}"]`)).toBeVisible();
   await noHorizontalScroll(page);
   await submitSection(page);

### frontend/next.config.ts: production -> proposed

### frontend/package-lock.json: production -> proposed
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/package-lock.json b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/package-lock.json
index 8c940e2..a1b3cff 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/package-lock.json
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/package-lock.json
@@ -792,5 +792,4 @@
       "resolved": "https://registry.npmjs.org/@emnapi/runtime/-/runtime-1.11.2.tgz",
       "integrity": "sha512-kyOl3X0DuTiT1h2ft8r2fYO8JYtU9a9Xis/zBSiGArNaagCOWx90N1k2wxp18czFDH+OgcWGb5ZP/XMt3dcyPA==",
-      "dev": true,
       "license": "MIT",
       "optional": true,
@@ -1099,5 +1098,4 @@
         "arm64"
       ],
-      "dev": true,
       "license": "Apache-2.0",
       "optional": true,
@@ -1122,5 +1120,4 @@
         "x64"
       ],
-      "dev": true,
       "license": "Apache-2.0",
       "optional": true,
@@ -1145,5 +1142,4 @@
         "arm64"
       ],
-      "dev": true,
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1162,5 +1158,4 @@
         "x64"
       ],
-      "dev": true,
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1179,5 +1174,7 @@
         "arm"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1196,5 +1193,7 @@
         "arm64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1213,5 +1212,7 @@
         "ppc64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1230,5 +1231,7 @@
         "riscv64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1247,5 +1250,7 @@
         "s390x"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1264,5 +1269,7 @@
         "x64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1281,5 +1288,7 @@
         "arm64"
       ],
-      "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1298,5 +1307,7 @@
         "x64"
       ],
-      "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "LGPL-3.0-or-later",
       "optional": true,
@@ -1315,5 +1326,7 @@
         "arm"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1338,5 +1351,7 @@
         "arm64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1361,5 +1376,7 @@
         "ppc64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1384,5 +1401,7 @@
         "riscv64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1407,5 +1426,7 @@
         "s390x"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1430,5 +1451,7 @@
         "x64"
       ],
-      "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1453,5 +1476,7 @@
         "arm64"
       ],
-      "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1476,5 +1501,7 @@
         "x64"
       ],
-      "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "Apache-2.0",
       "optional": true,
@@ -1499,5 +1526,4 @@
         "wasm32"
       ],
-      "dev": true,
       "license": "Apache-2.0 AND LGPL-3.0-or-later AND MIT",
       "optional": true,
@@ -1519,5 +1545,4 @@
         "arm64"
       ],
-      "dev": true,
       "license": "Apache-2.0 AND LGPL-3.0-or-later",
       "optional": true,
@@ -1539,5 +1564,4 @@
         "ia32"
       ],
-      "dev": true,
       "license": "Apache-2.0 AND LGPL-3.0-or-later",
       "optional": true,
@@ -1559,5 +1583,4 @@
         "x64"
       ],
-      "dev": true,
       "license": "Apache-2.0 AND LGPL-3.0-or-later",
       "optional": true,
@@ -1857,4 +1880,7 @@
         "arm64"
       ],
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -1877,4 +1903,7 @@
         "arm64"
       ],
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -1897,4 +1926,7 @@
         "riscv64"
       ],
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -1917,4 +1949,7 @@
         "x64"
       ],
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -1937,4 +1972,7 @@
         "x64"
       ],
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2064,4 +2102,7 @@
         "arm64"
       ],
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2080,4 +2121,7 @@
         "arm64"
       ],
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2096,4 +2140,7 @@
         "x64"
       ],
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2112,4 +2159,7 @@
         "x64"
       ],
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2371,4 +2421,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2388,4 +2441,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2405,4 +2461,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -2422,4 +2481,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3605,4 +3667,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3619,4 +3684,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3633,4 +3701,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3647,4 +3718,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3661,4 +3735,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3675,4 +3752,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3689,4 +3769,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3703,4 +3786,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3717,4 +3803,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MIT",
       "optional": true,
@@ -3731,4 +3820,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MIT",
       "optional": true,
@@ -7659,4 +7751,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MPL-2.0",
       "optional": true,
@@ -7680,4 +7775,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MPL-2.0",
       "optional": true,
@@ -7701,4 +7799,7 @@
       ],
       "dev": true,
+      "libc": [
+        "glibc"
+      ],
       "license": "MPL-2.0",
       "optional": true,
@@ -7722,4 +7823,7 @@
       ],
       "dev": true,
+      "libc": [
+        "musl"
+      ],
       "license": "MPL-2.0",
       "optional": true,

### frontend/public/sw.js: production -> proposed
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/public/sw.js b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/public/sw.js
index cf2426e..616e62a 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/public/sw.js
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/public/sw.js
@@ -31,7 +31,9 @@ const OFFLINE_URL = "/offline";
 self.addEventListener("install", (event) => {
   event.waitUntil(
-    caches.open(STATIC_CACHE).then((cache) => cache.addAll([OFFLINE_URL])).catch(() => {}),
+    caches
+      .open(STATIC_CACHE)
+      .then((cache) => cache.add(OFFLINE_URL))
+      .then(() => self.skipWaiting()),
   );
-  self.skipWaiting();
 });
 
@@ -114,11 +116,16 @@ async function safeCachePut(cacheName, request, response) {
     const cache = await caches.open(cacheName);
     await cache.put(request, response);
-  } catch {
-    // Best-effort only — the user already got the real response.
+  } catch (error) {
+    console.warn("[PWA] Could not cache a static asset:", error);
   }
 }
 
 async function cacheFirst(request) {
-  const cached = await caches.match(request);
+  let cached;
+  try {
+    cached = await caches.match(request);
+  } catch (error) {
+    console.warn("[PWA] Could not read the static asset cache:", error);
+  }
   if (cached) return cached;
   try {
@@ -133,4 +140,14 @@ async function cacheFirst(request) {
 }
 
+async function offlineFallback() {
+  try {
+    const response = await caches.match(OFFLINE_URL);
+    if (response) return response;
+  } catch (error) {
+    console.error("[PWA] Could not read the offline fallback:", error);
+  }
+  return Response.error();
+}
+
 self.addEventListener("fetch", (event) => {
   const { request } = event;
@@ -166,7 +183,5 @@ self.addEventListener("fetch", (event) => {
 
   if (request.mode === "navigate") {
-    event.respondWith(
-      fetch(request).catch(() => caches.match(OFFLINE_URL).then((res) => res || Response.error())),
-    );
+    event.respondWith(fetch(request).catch(() => offlineFallback()));
   }
   // Everything else (e.g. cross-origin third-party requests) is left

### frontend/scripts/verify-pwa.mjs: production -> proposed
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/scripts/verify-pwa.mjs b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/scripts/verify-pwa.mjs
index 5ce8e57..55e5743 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/scripts/verify-pwa.mjs
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/scripts/verify-pwa.mjs
@@ -131,5 +131,15 @@ console.log("\nService worker — sensitive data never cached");
     const cacheFirst = src.slice(src.indexOf("async function cacheFirst"), src.indexOf('self.addEventListener("fetch"'));
     assert.ok(/const response = await fetch\(request\)/.test(cacheFirst), "cacheFirst fetch has no network call");
-    assert.ok(/catch \(err\)/.test(cacheFirst) && cacheFirst.includes("Response.error()"), "cacheFirst fetch failure is not handled");
+    assert.ok(/catch(?:\s*\([^)]*\))?\s*\{\s*return Response\.error\(\);/.test(cacheFirst), "cacheFirst fetch failure is not handled");
+  });
+  await check("cache read failures fall through to the network", () => {
+    const cacheFirst = src.slice(src.indexOf("async function cacheFirst"), src.indexOf('self.addEventListener("fetch"'));
+    assert.ok(/caches\.match\(request\)[\s\S]*catch/.test(cacheFirst), "cache.match failure is not handled");
+    assert.ok(cacheFirst.indexOf("catch") < cacheFirst.indexOf("await fetch(request)"), "cache read failure prevents the network request");
+  });
+  await check("offline fallback cache errors return Response.error()", () => {
+    const fallback = src.slice(src.indexOf("async function offlineFallback"), src.indexOf('self.addEventListener("fetch"'));
+    assert.ok(/caches\.match\(OFFLINE_URL\)[\s\S]*catch/.test(fallback), "offline cache read failure is not handled");
+    assert.ok(fallback.includes("return Response.error()"), "offline fallback has no valid error response");
   });
   await check("API requests bypass respondWith and Cache Storage entirely", () => {
@@ -142,4 +152,9 @@ console.log("\nService worker — sensitive data never cached");
   await check("logout can clear the runtime cache via postMessage", () => assert.ok(src.includes("CLEAR_RUNTIME_CACHE")));
   await check("offline navigation fallback is wired", () => assert.ok(src.includes("OFFLINE_URL") && src.includes('mode === "navigate"')));
+  await check("failed offline-page precache cannot silently activate the new worker", () => {
+    const install = src.slice(src.indexOf('addEventListener("install"'), src.indexOf('addEventListener("activate"'));
+    assert.ok(install.includes("cache.add(OFFLINE_URL)"), "offline page is not precached");
+    assert.ok(!/\.catch\s*\(\s*\(\s*\)\s*=>\s*\{\s*\}\s*\)/.test(install), "offline precache failure is swallowed");
+  });
   const nextConfigSrc = read("next.config.ts");
   await check("service worker script is never browser-cached", () => {
@@ -149,4 +164,18 @@ console.log("\nService worker — sensitive data never cached");
 }
 
+console.log("\nDeployment asset consistency");
+{
+  const deploySrc = read("scripts/deploy-frontend.sh");
+  await check("older slot static assets are retained before slot reuse", () => {
+    assert.ok(/cp -an "\$slot\/static\/\." "\$current_dist\/static\/"/.test(deploySrc));
+  });
+  await check("retained static assets are copied into the new active build", () => {
+    assert.ok(/cp -an "\$current_dist\/static\/\." "\$slot\/static\/"/.test(deploySrc));
+  });
+  await check("deployment ID is provided to Next.js for version-skew protection", () => {
+    assert.ok(deploySrc.includes('NEXT_DEPLOYMENT_ID="$deploy_id"'));
+  });
+}
+
 console.log("\nOffline page + install UI");
 {
@@ -190,11 +219,11 @@ console.log("\nExisting lesson architecture untouched");
   const src = read("src/constants/lesson-sections.ts");
   const expectedSlugs = [
-    "video", "wortschatz", "wortschatz-quiz", "grammatik", "grammatik-quiz",
-    "lesen", "hoeren", "schreiben", "sprechen", "hausaufgabe", "ergebnis",
+    "video", "frage", "grammatik", "lesen", "hoeren",
+    "schreiben", "sprechen", "wortschatz", "yakuniy-test", "natijalar",
   ];
-  await check("all 11 student sections still present, in order", () => {
-    for (const slug of expectedSlugs) {
-      assert.ok(src.includes(`slug: "${slug}"`), `missing section slug "${slug}"`);
-    }
+  await check("all current student sections are present in order", () => {
+    const arrayBody = src.slice(src.indexOf("lessonSections: LessonSectionMeta[] = ["), src.indexOf("];"));
+    const actualSlugs = [...arrayBody.matchAll(/slug:\s*"([^"]+)"/g)].map(([, slug]) => slug);
+    assert.deepEqual(actualSlugs, expectedSlugs);
   });
   await check("lesson-quiz is not in the student nav array", () => {

### frontend/src/services/api.ts: production -> proposed
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/src/services/api.ts b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/src/services/api.ts
index 103326f..4f76345 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/originals/frontend/src/services/api.ts
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/src/services/api.ts
@@ -3,5 +3,5 @@ import { loginUrl } from "@/lib/auth-redirect";
 
 import { REQUEST_URL } from "@/src/constants/api";
-import { GET_TIMEOUT_MS, retryDelay } from "@/lib/network";
+import { GET_TIMEOUT_MS, refreshFailureResult, retryDelay } from "@/lib/network";
 import {
   getRefreshToken,
@@ -130,5 +130,8 @@ export async function refreshAccessToken(): Promise<string | null> {
         return response.data.access_token;
       })
-      .catch(() => null)
+      .catch((error: unknown) => {
+        if (!axios.isAxiosError(error)) throw error;
+        return refreshFailureResult(error, error.response?.status);
+      })
       .finally(() => {
         refreshPromise = null;

### frontend/src/lib/network.ts: target -> proposed test support
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/references/target/frontend/src/lib/network.ts b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/src/lib/network.ts
index 3824d04..742a3c5 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/references/target/frontend/src/lib/network.ts
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/src/lib/network.ts
@@ -28,4 +28,9 @@ export function isInvalidRefreshTokenStatus(status?: number): boolean {
 }
 
+export function refreshFailureResult(error: unknown, status?: number): null {
+  if (isInvalidRefreshTokenStatus(status)) return null;
+  throw error;
+}
+
 interface FailedRequest {
   response?: unknown;

### frontend/tests/unit/network.test.mjs: target -> proposed test support
diff --git a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/references/target/frontend/tests/unit/network.test.mjs b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/tests/unit/network.test.mjs
index bd34aee..02638da 100644
--- a/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/references/target/frontend/tests/unit/network.test.mjs
+++ b/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z/frontend/tests/unit/network.test.mjs
@@ -3,5 +3,5 @@ import assert from "node:assert/strict";
 import { test } from "node:test";
 
-import { apiBaseUrl, isInvalidRefreshTokenStatus, retryDelay } from "../../src/lib/network.ts";
+import { apiBaseUrl, isInvalidRefreshTokenStatus, refreshFailureResult, retryDelay } from "../../src/lib/network.ts";
 
 const page = (url) => new URL(url);
@@ -37,2 +37,20 @@ test("only a 401 refresh response means the refresh token was rejected", () => {
   assert.equal(isInvalidRefreshTokenStatus(undefined), false);
 });
+
+test("refresh failures clear authentication only after an explicit 401", () => {
+  const unauthorized = { response: { status: 401 } };
+  assert.equal(refreshFailureResult(unauthorized, 401), null);
+
+  const failures = [
+    [new Error("network error"), undefined],
+    [Object.assign(new Error("timeout"), { code: "ECONNABORTED" }), undefined],
+    [{ response: { status: 400 } }, 400],
+    [{ response: { status: 403 } }, 403],
+    [{ response: { status: 500 } }, 500],
+    [{ response: { status: 503 } }, 503],
+  ];
+
+  for (const [error, status] of failures) {
+    assert.throws(() => refreshFailureResult(error, status), (actual) => actual === error);
+  }
+});

```
