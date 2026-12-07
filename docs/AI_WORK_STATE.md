# AI work state (2026-12-07, overwrite each session)

## Done: Kreuzworträtsel – Deutschland Reise is LIVE (overlay 78, 2026-12-07)

Details `docs/GAMES_CROSSWORD.md`, module-registry 28, `current-state.md` (overlay row, backup `pre-crossword-20261207-024826`).
- Migration `a9d4e7c1b3f6` applied on production (6 tables, 10 rooms / 60 words seeded, all published, 0 attempts), backend restarted, frontend slot `.next-b`.
- Smoke OK: pages 200 on both hosts, anonymous 401 on the new APIs, 0 tracebacks, Telegram bots untouched.
- Before the deploy: full local backend suite 1676 passed / 3 known failures (known-issues #33); crossword tests, unit 166, E2E crossword + checkers all green.
- No test users, attempts or music uploads on production. **Not pushed to GitHub** (owner pushes from GitHub Desktop).

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; server checkout = HEAD `c1140b7d` + LF overlays).
2. Admin → Spiele → Krossvord: upload background music (none yet), optionally real painted art per city (SVG scenes are the default), pronunciation audio.
3. Dresden and Nürnberg are two-group crosswords (six A1 words cannot cross into one grid).
4. Real-device check of music / sound effects on a phone (only recipes and UI were tested locally).
5. `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched; not re-verified on a clean baseline).

## Older open items

- Mistral key stored on the server but the account answers 402 (owner must activate the free plan); NVIDIA key optional; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.

## Local stack

Test PG :54329 (`D:\vz_tmp\pgtest2`) is stopped after the session; backend / frontend are not running. Start commands: `.claude/rules/testing.md`.
