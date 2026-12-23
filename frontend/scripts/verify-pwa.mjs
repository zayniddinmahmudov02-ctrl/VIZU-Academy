// Plain-Node PWA smoke checks — no new test framework added (this repo
// has no Jest/Vitest/Playwright/Cypress at all yet; per the task's own
// instruction, one isn't introduced just for this). Run with:
//
//   node scripts/verify-pwa.mjs
//
// Static/source-level checks only (this isn't a runtime/browser test —
// there's no headless-browser tooling in this repo to actually load a
// page and inspect a live service worker registration or manifest
// response). Exits non-zero on the first failed assertion.

import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import sharp from "sharp";

const root = path.dirname(fileURLToPath(import.meta.url)) + "/..";
const read = (p) => readFileSync(path.join(root, p), "utf-8");

let passed = 0;
async function check(label, fn) {
  await fn();
  passed += 1;
  console.log(`  ok  ${label}`);
}

console.log("Manifest");
{
  const src = read("src/app/manifest.ts");
  await check("declares required manifest fields", () => {
    for (const field of [
      "name:", "short_name:", "description:", "start_url:", "scope:",
      "display:", "theme_color:", "background_color:", "icons:",
    ]) {
      assert.ok(src.includes(field), `manifest.ts missing "${field}"`);
    }
  });
  await check('name is "VIZU DEUTSCH", short_name is "VIZU"', () => {
    assert.ok(/name:\s*"VIZU DEUTSCH"/.test(src));
    assert.ok(/short_name:\s*"VIZU"/.test(src));
  });
  await check("display is standalone", () => assert.ok(/display:\s*"standalone"/.test(src)));
  await check("declares a maskable icon purpose", () => assert.ok(src.includes('purpose: "maskable"')));
  await check("references the official logo icons (constants/brand.ts)", () => {
    for (const k of ["BRAND_ICONS.icon192", "BRAND_ICONS.icon512", "BRAND_ICONS.maskable512"]) {
      assert.ok(src.includes(k), `manifest.ts doesn't reference ${k}`);
    }
  });
}

console.log("\nIcons on disk (official logo, made by scripts/generate-brand-assets.py)");
{
  const brand = read("src/constants/brand.ts");
  const icons = [
    ["public/branding/vizu-logo-original.jpg", 640, 640],
    ["public/branding/icon-192.png", 192, 192],
    ["public/branding/icon-512.png", 512, 512],
    ["public/branding/icon-maskable-192.png", 192, 192],
    ["public/branding/icon-maskable-512.png", 512, 512],
    ["public/branding/apple-touch-icon.png", 180, 180],
    ["public/branding/favicon-32.png", 32, 32],
    ["public/branding/vizu-logo-64.png", 64, 64],
    ["public/branding/vizu-logo-128.png", 128, 128],
    ["public/branding/vizu-logo-256.png", 256, 256],
  ];
  await check("no old logo files are left (public/icons, src/app/icon.svg)", () => {
    assert.ok(!existsSync(path.join(root, "public/icons")), "public/icons still exists");
    assert.ok(!existsSync(path.join(root, "src/app/icon.svg")), "src/app/icon.svg still exists");
  });
  for (const [rel, w, h] of icons) {
    await check(`${rel} exists at ${w}x${h}`, async () => {
      assert.ok(existsSync(path.join(root, rel)), `${rel} missing`);
      const meta = await sharp(path.join(root, rel)).metadata();
      assert.equal(meta.width, w, `${rel} width`);
      assert.equal(meta.height, h, `${rel} height`);
      assert.ok(brand.includes(rel.replace("public", "")), `${rel} is not referenced in src/constants/brand.ts`);
    });
  }
}

console.log("\nApple / iOS metadata (layout.tsx)");
{
  const src = read("src/app/layout.tsx");
  await check("appleWebApp.capable is set", () => assert.ok(src.includes("appleWebApp") && src.includes("capable: true")));
  await check("apple-mobile-web-app-capable meta present (Next 16 only emits the generic one by default)", () =>
    assert.ok(src.includes('"apple-mobile-web-app-capable": "yes"')),
  );
  await check("manifest is declared exactly once (file convention only, no redundant metadata.manifest)", () => {
    assert.ok(!/manifest:\s*"\/manifest\.webmanifest"/.test(src), "redundant explicit metadata.manifest field found");
  });
  await check("apple-touch-icon referenced", () => assert.ok(src.includes("BRAND_ICONS.appleTouch")));
  await check("viewportFit cover (safe-area support)", () => assert.ok(src.includes('viewportFit: "cover"')));
  await check("themeColor set", () => assert.ok(src.includes("themeColor")));
  await check("service worker registration mounted", () => assert.ok(src.includes("ServiceWorkerRegistration")));
}

console.log("\nSafe-area CSS");
{
  const src = read("src/app/globals.css");
  await check("body applies env(safe-area-inset-*)", () => {
    for (const side of ["top", "bottom", "left", "right"]) {
      assert.ok(src.includes(`env(safe-area-inset-${side})`), `missing safe-area-inset-${side}`);
    }
  });
}

console.log("\nService worker — sensitive data never cached");
{
  const src = read("public/sw.js");
  await check("sw.js exists and defines a fetch handler", () => assert.ok(src.includes('addEventListener("fetch"')));
  await check("registration failures are logged, not silently swallowed", () => {
    const swrSrc = read("src/components/pwa/service-worker-registration.tsx");
    assert.ok(swrSrc.includes("console.error"), "a failed navigator.serviceWorker.register() is invisible in DevTools");
  });
  await check("206 Partial Content is never cached (Cache Storage rejects it — real production bug)", () => {
    assert.ok(/status\s*===\s*200/.test(src), "isCacheableResponse must check status === 200, not just response.ok (206 is also .ok)");
    assert.ok(!/response\.ok\s*&&.*cache\.put/s.test(src), "a bare response.ok check before cache.put would still try to cache 206");
  });
  await check("Range requests (media seeking) bypass the cache entirely, in both directions", () => {
    assert.ok(src.includes('request.headers.has("range")'), "no request-side Range detection");
    assert.ok(/isRangeRequest\(request\)\s*\)\s*\{\s*\n\s*return;/.test(src), "fetch handler doesn't bail out early for Range requests");
  });
  await check("cache.put() failures are caught, never an unhandled rejection", () => {
    assert.ok(src.includes("safeCachePut"), "cache.put() is not wrapped in a try/catch helper");
  });
  await check("auth/admin/payments are in the never-cache list", () => {
    assert.ok(src.includes("Every dynamic API request bypasses Cache Storage"), "all API requests must bypass Cache Storage");
  });
  await check("static cache-miss fetches catch network failures", () => {
    const cacheFirst = src.slice(src.indexOf("async function cacheFirst"), src.indexOf('self.addEventListener("fetch"'));
    assert.ok(/const response = await fetchWithRetry\(request\)/.test(cacheFirst), "cacheFirst fetch has no network call");
    assert.ok(/catch(?:\s*\([^)]*\))?\s*\{\s*return Response\.error\(\);/.test(cacheFirst), "cacheFirst fetch failure is not handled");
  });
  await check("cache read failures fall through to the network", () => {
    const cacheFirst = src.slice(src.indexOf("async function cacheFirst"), src.indexOf('self.addEventListener("fetch"'));
    assert.ok(/caches\.match\(request\)[\s\S]*catch/.test(cacheFirst), "cache.match failure is not handled");
    assert.ok(cacheFirst.indexOf("catch") < cacheFirst.indexOf("await fetchWithRetry(request)"), "cache read failure prevents the network request");
  });
  await check("offline fallback cache errors return Response.error()", () => {
    const fallback = src.slice(src.indexOf("async function offlineFallback"), src.indexOf('self.addEventListener("fetch"'));
    assert.ok(/caches\.match\(OFFLINE_URL\)[\s\S]*catch/.test(fallback), "offline cache read failure is not handled");
    assert.ok(fallback.includes("return Response.error()"), "offline fallback has no valid error response");
  });
  await check("API requests bypass respondWith and Cache Storage entirely", () => {
    const fetchHandler = src.slice(src.indexOf('addEventListener("fetch"'));
    const apiBranch = fetchHandler.slice(fetchHandler.indexOf("Every dynamic API request"), fetchHandler.indexOf("if (request.mode"));
    assert.ok(apiBranch.includes("return;"), "API branch doesn't bypass respondWith");
    assert.ok(!apiBranch.includes("cache"), "API branch must not access Cache Storage");
  });
  await check("non-GET/HEAD requests are never intercepted", () => assert.ok(src.includes('request.method !== "GET"')));
  await check("logout can clear the runtime cache via postMessage", () => assert.ok(src.includes("CLEAR_RUNTIME_CACHE")));
  await check("offline navigation fallback is wired", () => assert.ok(src.includes("OFFLINE_URL") && src.includes('mode === "navigate"')));
  await check("failed offline-page precache cannot silently activate the new worker", () => {
    const install = src.slice(src.indexOf('addEventListener("install"'), src.indexOf('addEventListener("activate"'));
    assert.ok(install.includes("cache.add(OFFLINE_URL)"), "offline page is not precached");
    assert.ok(!/\.catch\s*\(\s*\(\s*\)\s*=>\s*\{\s*\}\s*\)/.test(install), "offline precache failure is swallowed");
  });
  const nextConfigSrc = read("next.config.ts");
  await check("service worker script is never browser-cached", () => {
    assert.ok(nextConfigSrc.includes('source: "/sw.js"'), "next.config.ts has no /sw.js cache policy");
    assert.ok(nextConfigSrc.includes('value: "no-cache, no-store, must-revalidate"'), "the /sw.js Cache-Control header is missing");
  });
}

console.log("\nDeployment asset consistency");
{
  const deploySrc = read("scripts/deploy-frontend.sh");
  await check("older slot static assets are retained before slot reuse", () => {
    assert.ok(/cp -an "\$slot\/static\/\." "\$current_dist\/static\/"/.test(deploySrc));
  });
  await check("retained static assets are copied into the new active build", () => {
    assert.ok(/cp -an "\$current_dist\/static\/\." "\$slot\/static\/"/.test(deploySrc));
  });
  await check("deployment ID is provided to Next.js for version-skew protection", () => {
    assert.ok(deploySrc.includes('NEXT_DEPLOYMENT_ID="$deploy_id"'));
  });
}

console.log("\nOffline page + install UI");
{
  await check("offline page exists", () => assert.ok(existsSync(path.join(root, "src/app/offline/page.tsx"))));
  await check("offline page has a retry action and branding", () => {
    const offlineSrc = read("src/app/offline/page.tsx");
    assert.ok(offlineSrc.includes("OfflineRetryButton"), "offline page has no retry button");
    assert.ok(offlineSrc.includes("Logo"), "offline page has no VIZU Academy branding");
    const retrySrc = read("src/app/offline/retry-button.tsx");
    assert.ok(retrySrc.includes("window.location.reload()"), "retry button doesn't actually retry");
  });
  await check("install prompt hook exists", () => assert.ok(existsSync(path.join(root, "src/features/pwa/hooks/use-install-prompt.ts"))));
  const hookSrc = read("src/features/pwa/hooks/use-install-prompt.ts");
  await check("listens for beforeinstallprompt (Android/Chrome support detection)", () =>
    assert.ok(hookSrc.includes("beforeinstallprompt")),
  );
  await check("detects iOS separately from generic install support", () => assert.ok(hookSrc.includes("isIOSDevice")));
  const buttonSrc = read("src/components/pwa/install-app-button.tsx");
  await check("renders nothing when neither install path applies", () => {
    assert.ok(buttonSrc.includes("return null;"), "install button has no not-applicable fallback");
  });
  await check("iOS dialog: Escape closes, focus is managed", () => {
    assert.ok(buttonSrc.includes('"Escape"'), "dialog doesn't handle Escape");
    assert.ok(buttonSrc.includes("closeButtonRef.current?.focus()"), "dialog doesn't focus on open");
    assert.ok(buttonSrc.includes("openButtonRef.current?.focus()"), "dialog doesn't restore focus on close");
    assert.ok(buttonSrc.includes('role="dialog"') && buttonSrc.includes("aria-modal"), "dialog missing ARIA role");
  });
}

console.log("\nlogout clears runtime cache (token.ts)");
{
  const src = read("src/lib/token.ts");
  await check("removeToken triggers clearRuntimeCache", () => {
    const fn = src.slice(src.indexOf("export function removeToken"), src.indexOf("export function removeToken") + 300);
    assert.ok(fn.includes("clearRuntimeCache()"));
  });
}

console.log("\nExisting lesson architecture untouched");
{
  const src = read("src/constants/lesson-sections.ts");
  const expectedSlugs = [
    "video", "frage", "grammatik", "lesen", "hoeren",
    "schreiben", "sprechen", "wortschatz", "yakuniy-test", "natijalar",
  ];
  await check("all current student sections are present in order", () => {
    const arrayBody = src.slice(src.indexOf("lessonSections: LessonSectionMeta[] = ["), src.indexOf("];"));
    const actualSlugs = [...arrayBody.matchAll(/slug:\s*"([^"]+)"/g)].map(([, slug]) => slug);
    assert.deepEqual(actualSlugs, expectedSlugs);
  });
  await check("lesson-quiz is not in the student nav array", () => {
    const arrayBody = src.slice(src.indexOf("lessonSections: LessonSectionMeta[] = ["), src.indexOf("];"));
    assert.ok(!arrayBody.includes('slug: "lesson-quiz"'), "lesson-quiz leaked back into student nav");
  });

  const gateSrc = read("../backend/app/services/lesson_progress/section_gate.py");
  await check("no sequential gating (backend _compute_unlocked always true)", () => {
    assert.ok(gateSrc.includes("return {key: True for key in SECTION_ORDER}"));
  });
  await check("video completion threshold still 70%", () => {
    const vpSrc = read("../backend/app/services/video_progress/service.py");
    assert.ok(/70/.test(vpSrc), "70% threshold not found in video_progress service");
  });
}

console.log(`\n${passed} checks passed.`);
