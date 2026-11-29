# AI work state (handoff)

Updated 2026-11-29. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None in progress.

## Last completed

- **Dashboard layout redesign for 100 % / 50 % zoom — local only, NOT deployed** (frontend only; `module-registry.md` §18). tsc, eslint,
  unit 125, build ok; E2E dashboard / logo / search / auth / admin / panels 110 (known `battle-dashboard` photo failure ×2), purchase /
  premium / Medien 22 passed.
- **Deploy 38 on production** (owner, 2026-11-29): student dashboard redesign + working header search (`module-registry.md` §18).
  Server = `origin/main` `4c83564e`, clean; slot `.next-a`; backup `/var/backups/vizu/pre-ui-search-20261129-190959` (`current-state.md`).
- Overlays 34–37 the same day: `deploy-history.md` / `deployment-map.md`; Alembic `e1a7c4b9f2d6`.

## Waiting for the owner

1. The A1 course is open until its enrollment deadline 2026-12-05 (extend in Admin → Online Kurslar if wanted).
2. Push the deploy notes (docs only) when convenient. No auto-deploy call reached the server after the 23:03 push: check the GitHub
   Actions run and the secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`).
3. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` — known-issues #39 (changes student scores; fresh backup first).
4. Payment stays the manual card transfer; an automated provider needs merchant credentials.
5. A1–C1 level courses have no groups: approval opens the lessons only (tell which group per level if wanted).
6. 3 Schreiben sections wait for the Super Admin; the full official Schreiben table if the owner has it.

## Notes

- Local leftovers (gitignored): `backend/uploads/`, test files in `backend/app/protected_storage/`.
- `server-deploy.sh` lists changed paths with rename detection: a renamed file's old path stays on the server (a stale `.tsx` could break the
  build); fix with `--no-renames` in a later task.

## Last test results (2026-11-29)

Backend 1397 passed / 18 skipped / 1 known failure (#33, not rerun: no backend change). Search: unit 125, `global-search` 8, dashboard /
logo / Medien / vinyl 57. Redesign: tsc clean, production build ok;
E2E dashboard + logo + auth 74, marketplace 6, online-courses 5, panels 42, video + invitations 8, Medien / film, chat 12 + 13 passed
(`medien.spec` Musik player failed once, passed on rerun; `battle-dashboard` profile photo fails on stale local data). Marketplace needs a
fresh `tm_e2e_seed.py` and runs before `online-courses`.
