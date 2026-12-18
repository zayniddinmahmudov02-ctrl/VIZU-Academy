# Network Compatibility Fix Report

**Status:** Implemented and validated locally; not deployed.  
**Scope:** Prevent transient refresh-token transport/server failures from being treated as invalid credentials.

## Root cause

Both frontend API clients converted every refresh failure into `null`. Their callers interpret `null` as a rejected session, which can remove access/refresh tokens and redirect to login. The backend refresh endpoint uses HTTP 401 for invalid or expired refresh tokens; network failures and other HTTP statuses must not be treated as that outcome.

## Changes

- Added a shared predicate that recognizes only HTTP 401 as a rejected refresh token.
- Axios refresh handling now returns `null` only for an Axios 401. Network errors, timeouts, and other failures are rethrown.
- Fetch refresh handling now returns `null` only for HTTP 401. Other non-2xx responses become `ApiError` with status, parsed body when available, and request ID; fetch transport failures propagate.
- The refresh flow, token format/storage, concurrent-refresh guard, and backend behavior are unchanged. No non-idempotent request is retried.

## Files

- `frontend/src/lib/network.ts`
- `frontend/src/services/api.ts`
- `frontend/src/lib/api.ts`
- `frontend/tests/unit/network.test.mjs`

## Validation

- `node --disable-warning=MODULE_TYPELESS_PACKAGE_JSON --test tests/unit/network.test.mjs` — 3 passed.
- `npm run test:unit` — 203 passed.
- `npx eslint src/lib/network.ts src/services/api.ts src/lib/api.ts tests/unit/network.test.mjs` — passed.
- `npx tsc --noEmit -p tsconfig.json` — passed.

## Remaining issues

- Intermittent IPv6 TCP failures to Cloudflare were reproduced from the test network and cannot be fixed in application code. Confirm on the affected home Ethernet connection; see `NETWORK_AUDIT_REPORT.md`.
- The legacy fetch API wrapper still has no bounded GET timeout/retry. This was documented as a follow-up rather than changed in this auth-focused fix.
- No authenticated production account was used, and no deployment was performed.
- The production build and `verify:pwa` were not rerun for this auth-only change. The earlier `verify:pwa` run passed its PWA/deployment checks and then failed on an unrelated lesson-section guard expecting `wortschatz-quiz`.
