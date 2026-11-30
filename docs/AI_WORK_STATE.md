# AI work state (handoff)

Updated 2026-11-30. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None open. **Multilevel Modelltests 1–10 on production** (overlays 42 + 43, 2026-11-30): all keys entered; 2–10 are DRAFT until the owner
uploads the Hören audio and publishes (`docs/multilevel-modelltests.md`). Overlays 44 (connection fixes) and 45 (A2 completion + word lists) are live. Server = `afd07fca` +
4 uncommitted files until the owner pushes: then sync first (`current-state.md`). **Never restart / build during a live video lesson.**

**Standing authorization (owner, 2026-11-29 "deploy qil doim"):** release finished, tested changes without asking (usual backup and
checks). Still ask for a GitHub push, destructive / data steps and anything that failed tests.

## Last completed

- B1 course: 20 lessons from the book, 88 Lesen tasks verified and published; Hören waits (`docs/b1-course-status.md`).
- Deploy 39 (dashboard zoom layout), deploy 38 (redesign + header search), overlays 34–37: `deploy-history.md`; Alembic `e1a7c4b9f2d6`.

## Waiting for the owner

0. Check the 58 VIZU-written A2 translations (`data_sources.translation = vizu`). Cloudflare: switch HTTP/3 (QUIC) off. Push from GitHub Desktop. Multilevel 2–10: Hören audio, publish. B1: Hören audio / keys (lessons 11–20 have no audio).
1. The A1 course is open until its enrollment deadline 2026-12-05 (extend in Admin → Online Kurslar if wanted).
2. No auto-deploy call reached the server after the pushes of 23:03 and 23:55: check
   the GitHub Actions run and the secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`).
3. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` — known-issues #39 (changes student scores; fresh backup first).
4. Payment stays the manual card transfer; an automated provider needs merchant credentials.
5. A1–C1 level courses have no groups: approval opens the lessons only (tell which group per level if wanted).
6. 3 Schreiben sections wait for the Super Admin; the full official Schreiben table if the owner has it.

## Notes

- Local leftovers (gitignored): `backend/uploads/`, test files in `backend/app/protected_storage/`.
- `server-deploy.sh` lists changed paths with rename detection: a renamed file's old path stays on the server (a stale `.tsx` could break the
  build); fix with `--no-renames` in a later task.

## Last test results (2026-11-30)

Overlay 43 (keys): 97 Multilevel tests passed.
Overlay 42: backend 1404 passed / 18 skipped / 1 known failure (#33), unit 127, tsc, eslint, build `.next-e2e`, Multilevel E2E (all 9 specs
pass after updating two for the 35-question Hören; cancelled-attempt page checked once). `frontend/.next-e2e/` (gitignored) stays locally.
