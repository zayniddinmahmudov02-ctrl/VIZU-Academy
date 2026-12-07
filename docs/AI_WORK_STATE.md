# AI work state (2026-12-07, overwrite each session)

## Open now: Kreuzworträtsel – Deutschland Reise (LOCAL ONLY)
Owner restriction for this task: local work only – no production access, no deploy, no GitHub push, no production migration / env change. Nothing of it is on the server.

**Done and tested locally** (details `docs/GAMES_CROSSWORD.md`, module-registry 28):
- Backend `services/games/crossword/*`, `api/games/crossword.py`, models + migration `a9d4e7c1b3f6` (6 tables + seed 10 rooms / 60 words), page-management entry.
- Frontend map, rooms, grid, completion, sound + music, admin (cities, words, preview, publish, audio, settings), hub card, nav item, i18n uz/de, SVG scenes + map.
- Tests: `test_crossword` 34, `test_crossword_migration`, route-protection + page-management pass; unit 166 pass; E2E `crossword.spec.ts` 13 pass + 1 skipped (admin test on mobile, by design); `checkers.spec.ts` updated for 3 hub cards, all pass.

**Next (needs the owner):**
1. Review the game in the browser (local stack below), then push the tree from GitHub Desktop.
2. Deploy later via `vizu-deploy`: backup, migration `a9d4e7c1b3f6` SQL preview, backend restart (quiet moment), frontend slot deploy. Production still at head `f2a8c4d6e1b9`.
3. Optional: real painted art per city (admin upload per city), pronunciation audio, background music files (none uploaded yet).

## Known / not mine
- `battle-dashboard.spec.ts` "profile photo" fails in the leaderboard step (Battle code untouched by this task; not re-verified on a clean baseline).
- Dresden and Nürnberg are two-group crosswords (the six A1 words cannot cross into one grid).

## Local stack (all stopped at the end of the session)
To review: start test PG :54329 (`pg_ctl start -D D:\vz_tmp\pgtest2`), backend uvicorn :8000 on `vizu_gcr_e2e`, frontend `next start` :3000 from `.next-e2e` (`NEXT_DIST_DIR=.next-e2e` must be set for `next start`).
DBs `vizu_gcr_e2e` and `vizu_gcr_test` are at head `a9d4e7c1b3f6`; `vizu_gcr_mig` is used by the migration test.

## Older open items
- Mistral key stored on the server but the account answers 402 (owner must activate the free plan); NVIDIA key optional; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- Owner must push earlier overlays too (production tree is ahead of GitHub).
