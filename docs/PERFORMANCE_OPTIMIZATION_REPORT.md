# Performance review (2026-12-06)

Method: measurements on the local stack only (production build in `.next-e2e`, `next start`, uvicorn, PostgreSQL 18 with the E2E
database; one process, no network, no Cloudflare) and **read-only** statistics queries on the production database. Numbers are what
was measured; nothing below is an estimate. No earlier build of the same kind was kept, so there is no "before" for the tree prior
to the Hilfsfragen removal; the figures are the baseline for the next change (and no performance change was made in this task).

## Frontend (production build, local)

| Item | Value |
| --- | --- |
| `next build` (warm cache, Turbopack) | 41 s |
| Static JS | 216 files, 9.1 MB raw (largest chunks 671 / 481 / 446 KB raw) |
| Static CSS | 3 files, 0.26 MB |
| Pages (median / p95 of 15 requests) | `/` 15 / 36 ms, `/login` 22 / 23 ms, `/kurse` 37 / 183 ms, `/dashboard` 38 / 49 ms (HTML shell, data loads client-side) |

## Backend (local, 15 requests each)

| Endpoint | median | p95 |
| --- | --- | --- |
| `GET /health` | 13.8 ms | 42.7 ms |
| `GET /courses/` | 11.1 ms | 15.5 ms |
| `GET /vizu-pay/offers` | 11.6 ms | 19.1 ms |
| `POST /auth/login` | 234 ms | 244 ms (bcrypt cost; deliberate, do not lower) |
| `GET /users/me` | 11.7 ms | 14.3 ms |
| `GET /notifications/feed` | 15.5 ms | 25.4 ms |
| `GET /notifications/unread-count` | 15.8 ms | 19.0 ms |
| `GET /dashboard/me/learning-activity` | 16.0 ms | 23.1 ms |
| `GET /achievements/me` | 18.1 ms | 32.4 ms |
| `GET /battle/home` | 25.4 ms | 48.3 ms |
| `GET /medien/overview` | 20.5 ms | 34.5 ms |

The local database is nearly empty, so these show framework / code overhead, not production data volume.

## Production database (read-only statistics, 2026-12-06)

- Size 63 MB; largest table 7 MB; buffer cache hit ratio 99.94 %; 0 temp files; no open transaction; 14 idle + 1 active connection (limit 100).
- No table with more than 1000 dead tuples (autovacuum keeps up). No VACUUM FULL / REINDEX needed.
- Highest sequential-scan counts: `skill_exercise_options` (52 916 scans, 5 591 rows, 1 MB), `listening_options` (14 356 scans, 1 730 rows). `question_id` is indexed on both; the planner prefers a sequential scan on a table this small. **No index is recommended** (it would not change the plan).
- Unused non-unique indexes: all < 0.3 MB (e.g. `ix_dictionary_entries_search_de` 0.26 MB). **Not worth a migration.**
- Duplicate index definitions (4 pairs, all tiny): `uq_promo_codes_code` / `ix_promo_codes_code`, `managed_pages_route_key` / `ix_managed_pages_route`, `uq_media_player_prefs_user` / `ix_media_player_prefs_user_id`, `ix_promo_code_redemptions_order_id` / `uq_promo_redemption_order`. Safe SQL for a later cleanup (each statement only after checking the constraint is the unique one): `DROP INDEX IF EXISTS ix_promo_codes_code;` etc. Not done: the gain is bytes, the risk is non-zero.

## Changes made for performance

None that changes behaviour. The measurements show no bottleneck that justifies a change in a production system with exam traffic
(response times are low, the database is small and healthy). The only code changes in this task are the Hilfsfragen removal
(fewer routes and pages) and the security fixes (one extra SHA-256 per refresh and a regex test on exam text, both microseconds).

## Recommendations (not applied)

1. `use-section-gate.ts` polls every 15 s on every open lesson (shared key, 4 requests / min / student). It is display-only and already refreshes on focus and after completion; 60 s would cut those requests by 4×. Apply only after checking that every completion action invalidates `["section-gate", lessonId]`.
2. Response compression is done by Cloudflare (`Content-Encoding: br` on `/` and the API, verified). The app has no GZip middleware; not needed behind Cloudflare.
3. Largest raw chunk is 671 KB: inspect with `@next/bundle-analyzer` before splitting; do it on a branch with the same E2E set.
4. Keep the existing pool settings (10 + 20, `20-stability.conf`); the server has 2 CPUs. Do not raise them (measured: 1 active of 100 connections).
5. Caching: only public, non-personalised catalogue data is eligible (`/courses/`, `/vizu-pay/offers`, covers already `max-age=86400`). The gain would be ~10 ms per request; a Redis layer is **not** justified.

## Not measured (and why)

Browser metrics (LCP / CLS / INP), mobile and real-network timings need Lighthouse against production through Cloudflare; running it
against the live site was out of scope for a local-only task. Memory / CPU of production: `sysstat` history exists on the server
(28 days, see `deploy-history.md`); not re-read here.
