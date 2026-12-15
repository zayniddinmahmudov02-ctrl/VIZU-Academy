import path from "node:path";

import type { NextConfig } from "next";

// This directory (frontend/) is the project root. Without an explicit root,
// Next.js picks the directory of the top-most lockfile it finds — on the
// server a stray /opt/vizu/package-lock.json made it treat /opt/vizu as the
// workspace root. Both settings must point at the same directory.
const projectRoot = path.resolve(__dirname);

// Old lesson-player section slug -> VIZU LMS competency slug.
const LEGACY_SECTION_TO_COMPETENCY: Record<string, string> = {
  video: "einfuehrung",
  frage: "einfuehrung",
  grammatik: "grammatik",
  lesen: "lesen",
  hoeren: "hoeren",
  schreiben: "schreiben",
  sprechen: "sprechen",
  wortschatz: "wortschatz",
  "wortschatz-test": "wortschatz",
  "yakuniy-test": "abschlusstest",
  natijalar: "zusammenfassung",
};

// next/image: only our own uploads (the API address the build talks to) are optimized — the dashboard banner picture.
const apiUrl = (() => {
  try {
    return new URL(process.env.NEXT_PUBLIC_API_URL ?? "");
  } catch {
    return null;
  }
})();

const nextConfig: NextConfig = {
  images: {
    remotePatterns: apiUrl
      ? [{ protocol: apiUrl.protocol.replace(":", "") as "http" | "https", hostname: apiUrl.hostname, port: apiUrl.port, pathname: "/uploads/**" }]
      : [],
    // the optimizer refuses private addresses; only a local build (development, E2E) talks to the API on this machine
    dangerouslyAllowLocalIP: apiUrl ? ["127.0.0.1", "localhost"].includes(apiUrl.hostname) : false,
  },
  // The VIZU LMS (/kurse, /lektion) replaces the old course pages and lesson
  // player. Their code stays in the repo (rollback = revert this block); old
  // links / bookmarks land on the matching new page. 307 = not cached.
  async redirects() {
    return [
      { source: "/courses", destination: "/kurse", permanent: false },
      { source: "/courses/:level", destination: "/kurse/:level", permanent: false },
      { source: "/lessons", destination: "/kurse", permanent: false },
      ...Object.entries(LEGACY_SECTION_TO_COMPETENCY).map(([section, competency]) => ({
        source: `/lessons/:lessonId/${section}`,
        destination: `/lektion/:lessonId/${competency}`,
        permanent: false,
      })),
      { source: "/lessons/:lessonId/:section", destination: "/lektion/:lessonId", permanent: false },
      { source: "/lessons/:lessonId", destination: "/lektion/:lessonId", permanent: false },
      // the old admin Courses / Videos pages were removed; Kurse (LMS) replaces them
      { source: "/admin/courses", destination: "/admin/kurse", permanent: false },
      { source: "/admin/courses/:courseId", destination: "/admin/kurse", permanent: false },
      { source: "/admin/videos", destination: "/admin/kurse", permanent: false },
      // The student Profile page was merged into Settings.
      { source: "/profile", destination: "/settings", permanent: false },
      // Hilfsfragen / Support was removed (2026-12-06): old links (notifications, bookmarks) land on "Ustozga Savol" / the admin start page.
      { source: "/support", destination: "/ustozga-savol", permanent: false },
      { source: "/support/:path*", destination: "/ustozga-savol", permanent: false },
      { source: "/admin/support", destination: "/admin", permanent: false },
      // "VIZU Dame" (10×10) became "Shashka" (2026-12-06): old links land on the same pages under /spiele/shashka.
      { source: "/spiele/dame", destination: "/spiele/shashka", permanent: false },
      { source: "/spiele/dame/:path*", destination: "/spiele/shashka/:path*", permanent: false },
      // Legacy A2 Audio bookmarks now open the A2 controls in Media Management.
      { source: "/admin/media-management/a2-audio", destination: "/admin/media-management?level=A2", permanent: false },
      // Short, shareable APK link → the API stream of the latest published release (404 until one exists).
      { source: "/downloads/android/latest.apk", destination: "/api/v1/app/android/latest.apk", permanent: false },
      // the stable public APK address (always the latest published release; the file itself comes from the API)
      { source: "/downloads/vizu-deutsch.apk", destination: "/api/v1/app/android/latest.apk", permanent: false },
      { source: "/app", destination: "/download", permanent: false },
    ];
  },
  // Baseline security headers (nothing set them before: neither nginx nor
  // Cloudflare). Deliberately NOT X-Frame-Options / CSP frame-ancestors:
  // Telegram Web opens the Mini App (/auth/telegram) inside an iframe, and
  // NOT Permissions-Policy: Sprechen records from the microphone.
  async headers() {
    return [
      {
        source: "/sw.js",
        headers: [
          { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
          { key: "Pragma", value: "no-cache" },
          { key: "Expires", value: "0" },
        ],
      },
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Strict-Transport-Security", value: "max-age=31536000" },
        ],
      },
    ];
  },
  turbopack: {
    root: projectRoot,
  },
  outputFileTracingRoot: projectRoot,
  // `next build` empties and rewrites its output directory. Building into
  // the live `.next` while `next start` serves from it produces missing
  // BUILD_ID / client reference manifests / pages/500.html (HTTP 500s) for
  // the whole build. scripts/deploy-frontend.sh builds into a staging
  // directory via NEXT_DIST_DIR and swaps it in only after a successful
  // build; unset (dev, plain `npm run build`, `next start`) it stays `.next`.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  // Lets the browser de-minify a production error's stack trace back to
  // real file/line/component names (e.g. React error #310's minified
  // frames like "Object.ol [as useMemo]") instead of requiring a guess —
  // pure DevTools-side diagnostics, no runtime/behavior change, no
  // extra bytes shipped to the page itself (source maps are a separate
  // fetch DevTools makes on demand).
  productionBrowserSourceMaps: true,
};

export default nextConfig;
