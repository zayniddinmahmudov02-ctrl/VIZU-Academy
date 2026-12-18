# Production Deployment Readiness

## Decision

**HOLD — proposal prepared, deployment not authorized by this task.**

The conflict resolution is isolated and tested, but the proposal is not part of GitHub `main`; the target SHA alone does not include the new regression test or the correction for the stale PWA verifier assertion. Do not deploy `df8f3cca3f6989f741b20a538349ae0c8e1080b1` as-is.

## Current production state

- HEAD remains `c1140b7dc5e97440f69df67fb8e511d76c96445f`.
- Active frontend slot remains `.next-a`; previous slot `.next-b`.
- The production worktree remains at 231 tracked changed/deleted paths and 1,121 untracked paths.
- All six conflicted live files still match their saved SHA-256 originals.
- No production file, environment file, Nginx/systemd setting, database, upload, recording, or media file was changed.
- A checksummed **code-only** copy exists at `/var/backups/vizu/conflict-reconciliation-df8f3cca-20261218T030911Z/`. This is not a deployment backup.

## Validation status

| Check | Result |
| --- | --- |
| Frontend unit tests | PASS — 204/204 |
| ESLint | PASS — five changed frontend files |
| TypeScript | PASS — `tsc --noEmit -p tsconfig.json` |
| PWA verification | PASS — 54 checks |
| E2E spec syntax | PASS |
| E2E browser scenario | NOT RUN — local seeded stack/Playwright binary unavailable; production is prohibited |
| Lockfile checks | PASS — both lockfiles accepted by offline `npm ci --dry-run` |
| Production build | NOT RUN |
| Database/migration operation | NOT RUN |
| Deployment or service restart | NOT RUN |

The live apex and `www` login endpoints both returned HTTP 200 through Cloudflare with `cf-cache-status: DYNAMIC`. Nginx declares both hostnames and redirects HTTP to HTTPS while preserving the requested host. This was a read-only HEAD check, not a full route/cache audit.

## Required gates before any future deployment

1. Owner reviews and approves the exact files in [`proposed/`](./proposed/) and [`PRODUCTION_MERGE_DIFFS.md`](./PRODUCTION_MERGE_DIFFS.md).
2. Put the approved resolution and regression tests in a reviewed commit on GitHub `main`; record its new SHA. Do not deploy `df8f3cca...` alone: it lacks the proposed regression and stale-check correction.
3. Before changing the production checkout, create and verify the full production backup (database restore check and protected media/storage checksums).
4. Only with separate approval, reconcile the six server working-copy conflicts to the approved contents. A new commit alone does not clear local hash conflicts; do not assume `server-deploy.sh --check` will pass while those files still differ.
5. Run the documented read-only `server-deploy.sh --check <new-sha>` against the reconciled production worktree. Stop on any conflict or unexpected path classification.
6. Only after separate deployment authorization, review the offline migration preview and deploy using the existing A/B frontend script.
7. Verify the active slot, deployment ID, public/local pages, API health, static chunks, service logs, and rollback availability. Do not treat the homepage alone as success.

Prior read-only Alembic inspection showed database revision and current code head both at `e8c4a1f7b3d6`; no migration was pending then. Recheck at deployment time and run the documented SQL preview even if that revision remains unchanged.

## Remaining risks

- No full browser offline, service-worker upgrade, or live A/B switch test was run.
- `vizu-static-v5` remains the cache key; if un-hashed public assets change, review whether cache-version invalidation is required.
- Cloudflare reported `DYNAMIC` for the tested login responses, but only those two URLs were inspected.
- The E2E image overrides were syntax-checked, not exercised against a seeded local app.
