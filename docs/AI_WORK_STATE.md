# AI work state (handoff)

Updated 2026-12-06. Overwrite at the end of each substantial task (<= 40 lines). Details live in the linked docs, not here.

## Current task

**Everything is DEPLOYED (overlays 52, 54, 55, 56).** Last: overlay 56 (2026-12-06, owner follow-up, frontend only, 5 files): sidebar help card removed, dashboard card
"Sertifikatlar" replaced by "Medallar" (`/achievements`; certificates stay a sidebar entry); slot `.next-a` (deployment `c1140b7d-20261205221448`), backup
`/var/backups/vizu/pre-sidebar-medals-20261205-221211` (189 tables 0 differing), no restart, no migration. Before it: overlay 55 (master task "remove Hilfsfragen,
security audit, cache cleanup, performance review"): no migration (Alembic head `c4e8f1a6d2b9`), backup `pre-hilfs-removal-20261205-214238`.
Server checkout = HEAD `c1140b7d` + overlays up to 56. Reports: `docs/HILFSFRAGEN_REMOVAL_REPORT.md`, `SECURITY_AUDIT_REPORT.md`,
`PERFORMANCE_OPTIMIZATION_REPORT.md`, `CACHE_CLEANUP_REPORT.md`.

- Hilfsfragen: code / routes / UI gone, tables `support_tickets` / `support_messages` kept (2 tickets, 6 messages, 6 notification links), `/support` redirects to
  `/ustozga-savol`, `/admin/support` to `/admin`; the sidebar help card is gone (overlay 56). Future table drop = documented only (report), never automatic.
- Security fixes: Modelltest texts sanitized (`sanitize_rich_if_html`), refresh tokens stored as `sha256:` digests (legacy raw rows accepted until they rotate).
- Cache: local only (~5.6 GB freed); production caches untouched. Performance: measured, no change needed (numbers in the report).
Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend` (`.next-a` kept); code = `overlay-originals.tar`
in the backup dir (incl. the 11 deleted files). Refresh-token rollback needs nothing: old code still accepts raw rows, but digest rows would not match old code ->
users would have to log in again (sessions of the last hours only).

## Waiting for the owner

1. **Push the local tree from GitHub Desktop** (git is not available to Claude): overlays 55 + 56 are not in origin yet; then `server-deploy.sh --check`.
2. One student has an `IN_PROGRESS` support ticket and one an `ANSWERED` one (not readable in the app any more): answer through Ustozga Savol / Telegram; decide
   export + final drop of the two tables later.
3. Check the AI Teacher once as a real student (provider = the server's Gemini key); watch the first logins after overlay 55 (`journalctl -u vizu-backend`, `/auth/refresh`).
4. Recommendations needing approval (`SECURITY_AUDIT_REPORT.md`): attempt limit for `verify-admin-password`, Content-Security-Policy (report-only first), SSH / firewall /
   fail2ban / off-site backup checks, 4 duplicate DB indexes (tiny).
5. `D:\vz_tmp` holds ~1.2 GB of old server snapshots (`a1*_srv`, `a2_srv`, `a2`, `b1`, `book`): not caches, decide if they can go.
6. Older items: Goethe A1 real AI grading + Hoeren audio of Modelltest 1; 58 VIZU-written A2 translations; Cloudflare HTTP/3 off; B1 Hoeren audio; Sprechen historical
   results `apply --confirm d10d13fd051b` (known-issues #39); GitHub Actions auto-deploy secrets (`docs/github-auto-deploy.md`).

## Last test results (2026-12-06)

Backend full run **1505 passed, 18 skipped, 3 failed** (the 3 known #33). tsc clean, eslint clean on changed files, unit 141 / 141, build ok (41 s).
E2E (18 specs, desktop + Pixel 7, 222 tests): 154 passed, 3 failed: 1 mine (help card counted twice, test fixed + green), 2 unrelated stale / stateful specs
(known-issues #42). Server after install: 69 offline tests OK, production smoke: pages 200 on both hosts, redirects 307 -> 200, support APIs 404, health 200, 0 errors,
`nano_bot` / `telegram-cours2026` active.
Overlay 56: tsc + eslint clean; 6 dashboard / nav E2E specs (90 tests): 57 passed, 24 skipped, 3 failed = `teacher-marketplace` teacher profile (stateful, #42) + `battle-dashboard` profile photo desktop + mobile (leaderboard photo not shown; not touched by this
change, not yet analysed, passed in the earlier overlay-55 run).
