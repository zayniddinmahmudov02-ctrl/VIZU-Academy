# Production Conflict Resolution Report

**Status:** isolated proposal prepared for owner review; not deployed  
**Production HEAD:** `c1140b7dc5e97440f69df67fb8e511d76c96445f`  
**Target:** `df8f3cca3f6989f741b20a538349ae0c8e1080b1`  
**Production slot:** `.next-a` (previous slot `.next-b`)

## Isolation and preservation

- Compared the production working copies, production `HEAD`, and target commit in a detached Git worktree at `/var/tmp/vizu-reconcile-df8f3cca-20261218T030911Z`.
- Saved the six original production files, plus HEAD and target references, under `/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/`. `SHA256SUMS` verifies all copies.
- The six live production files still match their saved SHA-256 checksums. Production HEAD, slot, and status counts are unchanged (231 tracked changes/deletions and 1,121 untracked files).
- The local review workspace contains immutable baselines and the exact proposed files: see [`proposed/`](./proposed/) and [`SHA256SUMS`](./SHA256SUMS).
- The backup is a **code-only** snapshot; it is not the full database/media backup required for a deployment.

## Conflict-by-conflict resolution

### 1. `e2e/tests/goethe-a1.spec.ts`

- **Production behavior preserved:** both Hören and Sprechen image assertions remain, with the original filenames as defaults.
- **Target behavior integrated:** image names may be supplied through `E2E_HOEREN_IMAGE` and `E2E_SPRECHEN_IMAGE`, supporting seeded E2E content without weakening the assertions.
- **Proposed change:** use the target’s configurable selectors; there are no duplicate assertions.
- **Validation:** TypeScript syntax check passed. The Playwright scenario was not run; this worktree has no Playwright binary and the test requires the local seeded application stack.
- **Remaining risk:** the environment-variable overrides were not exercised in a browser test.

### 2. `frontend/next.config.ts`

- **Production behavior preserved:** the production file and target are semantically identical after normalizing line endings. This retains the explicit `frontend/` project root, `turbopack.root`, `outputFileTracingRoot`, `NEXT_DIST_DIR` slot selection, image policy, redirects, security headers, and source maps.
- **Target behavior integrated:** no additional Next config behavior is needed; the proposal uses the target file. The only difference from the live file is CRLF-to-LF normalization.
- **A/B and assets:** the checked deploy script builds the inactive slot, sets `NEXT_DIST_DIR` and `NEXT_DEPLOYMENT_ID`, and carries static chunks between slots. Next.js 16.2.10 documents the deployment ID as version-skew/cache-busting support.
- **Domain check:** apex and `www` `/login` both returned HTTP 200 through Cloudflare (`cf-cache-status: DYNAMIC`). Nginx serves both names and redirects HTTP to HTTPS while preserving `$host`; no apex/www canonical redirect was observed. The existing network helper’s unit test covers same-origin API selection on `www`.
- **Validation:** ESLint and TypeScript checks passed; live domain checks were read-only HEAD requests.
- **Remaining risk:** this did not test a real A/B switch or Cloudflare behavior for every route. The observed response included `Cache-Control: s-maxage=31536000` while Cloudflare reported `DYNAMIC`; confirm edge cache policy during a future deployment smoke test.

### 3. `frontend/package-lock.json`

- **Production state preserved for comparison:** the original production lockfile is retained and checksummed. Its root dependency and devDependency maps match the unchanged `package.json`.
- **Target behavior integrated:** the proposal uses the target lockfile, which also matches `package.json`.
- **Difference review:** both lockfiles have 782 package entries; package keys, versions, `resolved`, and `integrity` values are identical. The metadata differences are `dev` flags on 25 entries and `libc` platform metadata on 43 entries. No dependency version or tarball-integrity change was found.
- **Validation:** `npm ci --dry-run --ignore-scripts --offline` passed independently with both lockfiles; no `node_modules` directory was created.
- **Remaining risk:** a real dependency install was intentionally not run. The target lockfile is proposed to align the checkout with the target commit and retain reproducible package versions.

### 4. `frontend/public/sw.js`

- **Production behavior preserved:** cache-first handling for same-origin static assets, network-only API requests, Range-request bypass, network-first navigation, offline fallback, logout cache clearing, and deletion of old cache names remain.
- **Target behavior integrated:** cache writes and reads now log failures; a cache-read failure falls through to network; offline fallback cache errors return `Response.error()`; worker activation waits for successful offline-page precaching rather than silently activating without it.
- **Privacy and freshness:** neither version caches API responses. HTML navigation is not put in Cache Storage. Hashed Next assets use deployment-aware URLs, and the A/B deploy script retains older static chunks for version skew.
- **Validation:** the PWA verifier passed 54 checks, including API non-caching, Range handling, offline behavior, and A/B asset/deployment-ID checks.
- **Remaining risk:** no real browser offline/version-skew test was run. The existing static cache name remains `vizu-static-v5`; if stable-URL public assets (such as the manifest or icons) change, assess whether a cache-version bump is needed.

### 5. `frontend/scripts/verify-pwa.mjs`

- **Production checks preserved:** all 38 production source checks remain; one stale lesson-section check was rewritten rather than removed. The target adds six checks for cache-read fallback, offline-cache failure handling, safe worker install, retained slot assets, and deployment ID.
- **Additional correction:** both production and target copies had an obsolete lesson-section expectation. The current source has ten sections, not the old eleven. The proposal checks the current ten slugs in order and still verifies that `lesson-quiz` is not in the navigation array.
- **Validation:** the first PWA run exposed that stale assertion; after correcting it, `npm run verify:pwa` passed all 54 checks.
- **Remaining risk:** these are source-level checks, not a browser-level service-worker test.

### 6. `frontend/src/services/api.ts`

- **Production behavior preserved:** phone-verification redirects, auth-endpoint exclusions, silent `/users/me` handling, single-flight refresh, retry behavior, and successful token rotation remain.
- **Target behavior integrated:** only an Axios refresh response with HTTP 401 maps to `null`; network errors, timeouts, 400/403, and 5xx errors are rethrown. The normal login redirect/token cleanup therefore does not run for temporary failures.
- **Test support:** the proposal adds `refreshFailureResult` in [`network.ts`](./proposed/frontend/src/lib/network.ts) and a regression case in [`network.test.mjs`](./proposed/frontend/tests/unit/network.test.mjs). It checks that 401 maps to invalidation and temporary failures rethrow the original error.
- **Validation:** frontend unit tests passed (204/204), ESLint passed, and TypeScript passed.
- **Remaining risk:** the existing no-refresh-token logout path is unchanged. The new regression tests exercise the shared failure policy, not the browser’s storage APIs or navigation.

## Additional validation

- `npm run test:unit`: **204 passed, 0 failed**.
- ESLint: **passed** on the five changed frontend files.
- TypeScript: **passed** with `tsc --noEmit -p tsconfig.json`.
- PWA verification: **54 checks passed**.
- `git diff --check`: **passed** in the isolated worktree.
- E2E spec TypeScript syntax: **passed**; the E2E scenario itself was not run.
- No production build, service restart, database operation, migration, upload/media access, or deployment was performed.

## Approval

The exact proposal is in [`proposed/`](./proposed/); the unified differences are in [`PRODUCTION_MERGE_DIFFS.md`](./PRODUCTION_MERGE_DIFFS.md). No proposed file has been copied into the production checkout. Review and approve before creating/publishing a commit or invoking any deployment procedure.
