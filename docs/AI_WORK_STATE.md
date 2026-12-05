# AI work state (handoff)

Updated 2026-12-06 (later). Overwrite at the end of each substantial task (<= 40 lines). Details live in the linked docs, not here.

## Current task

**Master task "Battle scoring, Games hub, professional online checkers": implemented and tested LOCALLY, NOT deployed, NOT pushed.** Owner restriction: no deploy, no
GitHub push, no production migration / restart / DB access until the owner approves. Production is unchanged: overlays 52, 54, 55, 56 are live, Alembic head on
the server is still `c4e8f1a6d2b9`; the local tree has the new head `d7a3c5e9b1f2` (additive, 8 `checkers_*` tables + 1 index).

- Battle: 500-point levels (mapping only, stored points unchanged), server bonuses, daily caps, weekly / monthly / Top-100 boards, level panel.
- Spiele hub `/spiele` (sidebar "Spiele" replaces the Battle entry; `/battle` unchanged). VIZU Dame `/spiele/dame`: FMJD 10x10, server-authoritative moves,
  quick match + private rooms, Elo (backend only, start 1000), one German-Uzbek card per valid move, replay, profile block (Settings), admin `/admin/games/checkers`.
- **Polling, not WebSocket** (one uvicorn worker, no websockets lib, no nginx upgrade for `/api`): documented in `docs/GAMES_CHECKERS.md` §4 / §10, known-issues #45.
- Docs: `docs/GAMES_CHECKERS.md` (main), module-registry §26 + §20, api-registry, database-map, frontend-map, battle-overview, recent-changes.

## Waiting for the owner

1. **Decide whether / when to deploy** the games work (needs: backup, migration `d7a3c5e9b1f2` review, overlay or push, frontend slot deploy, smoke test). Also
   confirm: polling accepted for launch? rank ranges (Anfänger…Großmeister) OK? no computer opponent / chat OK?
2. **Push from GitHub Desktop** (git is not available to Claude): overlays 55 + 56 plus this local work are not in origin; then `server-deploy.sh --check`.
3. Older items: Hilfsfragen tickets (known-issues #43), security recommendations (#44, `SECURITY_AUDIT_REPORT.md`), `D:\vz_tmp` old server snapshots (~1.2 GB),
   Goethe A1 real AI grading + Hoeren audio, B1 Hoeren audio, Sprechen historical results (`#39`), GitHub Actions auto-deploy secrets.

## Local environment left running / to clean

Local E2E stack (uvicorn :8000, `next start` :3000, test Postgres :54329) may still be up; stop by port when done. `.next-e2e` kept (font cache).

## Last test results (2026-12-06, local)

Games work: backend `test_checkers_rules` 24, `test_checkers` 30, `test_checkers_migration` + `test_battle` green; unit `checkers-board`; E2E `checkers.spec.ts` with two
independent browser contexts on desktop and Pixel 7 emulation green (match, moves, cards, reconnect, rating once, leaderboard, replay, IDOR, rooms, admin RBAC).
Updated stale specs: `battle`, `battle-dashboard`, `dashboard-nav` (Spiele entry, new scoring). Known unrelated E2E failures: `profile-photo` test, stateful specs (#42).
Locally measured polling load: 20 players = 24 req/s, p50 84 ms, p95 137 ms, 0 errors. Full backend regression: **1566 passed, 18 skipped, 3 failed** (exactly the known #33). tsc clean, eslint clean on changed frontend files, unit 149 / 149.
