# Deployment Checklist — Network Compatibility Fix

**Current state:** Not authorized or deployed. These steps are for a separately approved release.

## Before deployment

- [ ] Owner reviews the local changes and explicitly authorizes a release. Do not push to `main` or deploy from this audit.
- [ ] Preserve the earlier local PWA reliability changes in the same worktree; they are also not deployed.
- [ ] After the owner publishes the intended commit, run `bash scripts/deploy/server-deploy.sh --check <sha>` and inspect the planned changes against the production checkout.
- [ ] Verify `vizu-backend`, `vizu-frontend`, and Nginx are active; check the active frontend slot, free disk, current Alembic revision, and upstream changes.
- [ ] Complete the required verified pre-deploy backup (PostgreSQL dump + restore check, protected listening storage archive + hashes, metadata, and checksums). Stop if any verification fails.
- [ ] Confirm the release is frontend-only: no backend change, database change, migration, `.env` change, Cloudflare change, or Nginx change is expected.
- [ ] Run the local frontend checks:

  ```powershell
  Set-Location D:\Projects\VIZU-Academy\frontend
  npm run test:unit
  npx eslint src/lib/network.ts src/services/api.ts src/lib/api.ts tests/unit/network.test.mjs
  npx tsc --noEmit -p tsconfig.json
  ```

## Deployment

- [ ] Prefer the approved push/auto-deploy path after the server check; do not manually overlay files over an unknown production revision.
- [ ] If an authorized manual frontend deploy is required, use `frontend/scripts/deploy-frontend.sh`; never build in the live `.next-a` or `.next-b` slot.
- [ ] No migration or backend restart is expected for this change.
- [ ] Do not create test accounts, forge tokens, or exercise payment/media writes on production.

## Smoke checks

- [ ] Verify `/`, `/login`, and `/kurse` return 200 on both apex and `www`.
- [ ] Verify `/api/v1/health` returns 200 and anonymous `/api/v1/users/me` returns 401.
- [ ] Verify CORS preflight for both production origins.
- [ ] Verify `/sw.js` remains `no-cache, no-store, must-revalidate` and the current login chunk is 200 with immutable caching.
- [ ] Check the active deployment ID, frontend/backend/Nginx health, and recent logs for new errors.
- [ ] Confirm `nano_bot` and `telegram-cours2026` remain active and untouched.
- [ ] Record only the steps actually completed, including backup path, revision, slot, smoke results, and remaining gaps.

The reported IPv6 route is not a deployment issue. Do not change DNS, Cloudflare IPv6 settings, TLS, Nginx, or canonical-host behavior as part of this release.
