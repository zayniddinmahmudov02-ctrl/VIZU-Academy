# AI work state (2026-12-07, overwrite each session)

## READY, NOT DEPLOYED (overlay 82): Kreuzworträtsel part 2 "Frankreich Reise" + M4A music

Owner request: accept M4A for crossword background music; second part = France map, 10 cities, A2, 7 words per room.
Built and tested locally; the production deploy was NOT run (the auto-mode classifier blocked the first SSH step, the owner has not asked for a deploy in this task). Nothing was changed on the server.

- Code: migration `e7c2a5d9b1f4` (down `d4b7f1a9c6e2`: `crossword_rooms.part` + 10 rooms / 70 words + 10 stored layouts), `config.PARTS`, play / admin / puzzle / assets (M4A), frontend part tabs + France map + 11 SVG, i18n, tests. Details `docs/GAMES_CROSSWORD.md`, module-registry 28, `recent-changes.md`.
- Local tests: `test_crossword*` pass, tsc / eslint clean, unit 169, E2E `crossword.spec.ts` 15 passed / 1 skipped (desktop-only on mobile project).
- Staged for deploy (`D:\vz_tmp\work`): `fr_stage.py` -> `fr_overlay.tar` (34 files, LF, sha `17e9eab10b5da1b8…`) + `fr_10_install.sh` (backup + restore check + drift check + install + offline preview). Fresh server inventory taken 13:42 CET (`vc_inv.tsv`, server HEAD `c1140b7d`); the change set equals exactly the 17 changed + 17 new files. Next: `fr_10_install.sh` -> migrate + quiet-window restart (copy `ww_20_migrate_restart.sh`, new backup dir, `alembic upgrade head`, head must be `e7c2a5d9b1f4`) -> `deploy-frontend.sh` -> probes (20 rooms / 130 words, `part` column, 10 layouts, pages 200, anonymous 401, bots active).
- Heads-up: a 7-word grid takes up to 3.5 s to search, so the France layouts are stored by the migration (`rooms_fr_layouts.json`, regenerate with `python -m app.scripts.crossword_fr_layouts` if the word lists change).

## Open (needs the owner / staff)

1. Say "deploy" (or allow the SSH step) to release overlay 82.
2. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-81 and now 82 locally).
3. Staff: enable VC courses per course when ready; watch the first days of rewards. Cash-out stays closed.
4. Kreuzworträtsel: background music upload (M4A now accepted), real-device check of sounds.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) may still run; empty `backend/uploads` was created for HTTP tests (safe to delete); no `.next-e2e` kept.
