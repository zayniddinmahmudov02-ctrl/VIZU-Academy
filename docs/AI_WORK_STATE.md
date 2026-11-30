# AI work state (handoff)

Updated 2026-11-30. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None open. **B1 course: all 20 lessons from the book are on production** (2026-11-30, overlays 40 + 41; `docs/b1-course-status.md`).
Server = `767ba46b` + 6 uncommitted files until the owner pushes: then sync before the next deploy (`current-state.md`).

**Standing authorization (owner, 2026-11-29 "deploy qil doim"):** release finished, tested changes without asking (usual backup and
checks). Still ask for a GitHub push, destructive / data steps and anything that failed tests.

## Last completed

- Deploy 39 (dashboard zoom layout), deploy 38 (redesign + header search), overlays 34–37: `deploy-history.md`; Alembic `e1a7c4b9f2d6`.

## Waiting for the owner

0. B1: push the code (lesson 20 is not on GitHub); check Lesen keys; Hören audio / keys.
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

Backend 1404 passed / 18 skipped / 1 known failure (#33). Unit 127, tsc, build, E2E B1 + gating + all-lesson page check 10 passed
(before overlay 40). Overlay 41 (content only): 20 documents build, local import of 17–20, 1 834 B1 questions graded right / empty /
wrong without a problem; no E2E rerun. `frontend/.next-e2e/` (gitignored) could not be removed by Claude (access blocked).
