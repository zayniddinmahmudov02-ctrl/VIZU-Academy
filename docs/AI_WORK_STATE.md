# AI work state (handoff)

Updated 2026-12-06 (overlay 57). Overwrite at the end of each substantial task (<= 40 lines). Details live in the linked docs, not here.

## Current task

**Everything is DEPLOYED (overlays 52, 54, 55, 56, 57).** Last: overlay 57 (2026-12-06, owner: "deploy it full"): Spiele hub + VIZU Dame (online International draughts) +
Battle 500-point levels. 65 files (21 changed + 44 new), migration `d7a3c5e9b1f2` (8 `checkers_*` tables, 60 seed words, 1 ledger index; additive) applied, backend restarted
2026-12-06 00:00 (health 200, 0 tracebacks), frontend slot `.next-b` (deployment `c1140b7d-20261206000156`, previous `.next-a` kept for rollback). Backup
`/var/backups/vizu/pre-spiele-dame-20261205-235619` (restore check 189 tables, 0 differing, originals tar, overlay tar, migration preview). Server checkout = HEAD
`c1140b7d` + overlays up to 57. Main doc: `docs/GAMES_CHECKERS.md`; module-registry §26.

- Battle: 500-point levels (mapping only, stored points unchanged), server bonuses, daily caps, weekly / monthly / Top-100 boards. Sidebar "Spiele" (`/spiele`) replaces the
  Battle entry; `/battle` unchanged.
- VIZU Dame: FMJD 10x10, server-authoritative, quick match + friend rooms, Elo backend-only (start 1000), one German-Uzbek card per move, replay, profile block, admin
  `/admin/games/checkers`. **Polling, not WebSocket** (known-issues #45).
- Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend`; code = `overlay-originals.tar` in the backup dir
  (the 44 new files can stay). The migration is additive and is never rolled back automatically (a downgrade drops the `checkers_*` tables = deletes Dame data).

## Waiting for the owner

1. **Push the local tree from GitHub Desktop** (git is not available to Claude): overlays 55 + 56 + 57 are not in origin yet; then `server-deploy.sh --check`.
2. Watch the first real Dame games: `journalctl -u vizu-backend`, Admin → Dame (Auffälligkeiten, Meldungen), `/spiele/dame`. No match was played on production by Claude
   (no test users). Confirm the rank bands (Anfänger…Großmeister) and that polling is enough; WebSocket only if load requires it.
3. Hilfsfragen tickets (known-issues #43), security recommendations (#44, `SECURITY_AUDIT_REPORT.md`), `D:\vz_tmp` old server snapshots (~1.2 GB), Goethe A1 real AI
   grading + Hoeren audio, B1 Hoeren audio, Sprechen historical results (#39), GitHub Actions auto-deploy secrets.

## Last test results (2026-12-06)

Local: backend full run 1566 passed, 18 skipped, 3 failed (the known #33); tsc + eslint clean on changed files; unit 149 / 149; E2E `checkers.spec.ts` with two
independent browser contexts (desktop + Pixel 7) green; polling load 20 players = 24 req/s, p95 137 ms. Server after install: 56 offline tests OK, `import app.main` ok,
drift check passed, restore check ok. Production smoke: pages 200 on both hosts (`/spiele`, `/spiele/dame`, `/spiele/dame/rangliste`, `/battle`, `/battle/rangliste`,
`/admin/games/checkers`, `/settings`), anonymous `/games/checkers/*` + `/admin/games/checkers/*` 401, health 200, `nano_bot` / `telegram-cours2026` active.
Known unrelated E2E failures: `profile-photo`, stateful specs (#42).
