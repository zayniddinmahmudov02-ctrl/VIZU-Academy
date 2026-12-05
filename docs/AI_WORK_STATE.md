# AI work state (handoff)

Updated 2026-12-05. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

**Production audit 2026-12-05 (known-issues #23, QueuePool hangs): fixed, deployed, verified** - `release_db(db)` in 41 file endpoints, auth deps in the
threadpool, web pool 10 + 20, `WorkerSessionLocal` for workers, systemd `20-stability.conf`. **32 backend files uncommitted** (local = server).

**Standing authorization (owner, 2026-11-29 "deploy qil doim"):** release finished, tested changes without asking (usual backup and
checks). Still ask for a GitHub push, destructive / data steps and anything that failed tests.

## Last completed

- Modelltest access (2026-12-01): first attempt of Multilevel MT1 / Goethe A1 MT1 is free, MT 2–10 need Premium / the A1 course; A1 price 49 000 UZS.

## Waiting for the owner

0. Goethe A1: try one real AI grading (Schreiben / Sprechen) and the Hören audio of Modelltest 1; push from GitHub Desktop. Check the 58 VIZU-written A2 translations
   (`data_sources.translation = vizu`). Cloudflare: switch HTTP/3 (QUIC) off. B1: Hören audio / keys (lessons 11–20 have no audio).
1. The A1 course is open until its enrollment deadline 2026-12-05 (extend in Admin → Online Kurslar if wanted).
2. No auto-deploy call reached the server after the pushes of 23:03 and 23:55: check
   the GitHub Actions run and the secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`).
3. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` — known-issues #39 (changes student scores; fresh backup first).
4. Payment stays the manual card transfer; an automated provider needs merchant credentials.
5. A1–C1 level courses have no groups: approval opens the lessons only (tell which group per level if wanted).
6. 3 Schreiben sections wait for the Super Admin; the full official Schreiben table if the owner has it.
7. Audit 2026-12-05: commit + push the 32 files from GitHub Desktop (else the next `git checkout` / auto-deploy of the server tree reverts the fix). Approvals
   asked in the audit report: SSH hardening / fail2ban, open ports 8000 / 3000 / 10000, journald cap, `idle_in_transaction_session_timeout`.

## Notes

- Local leftovers (gitignored): `backend/uploads/`, test files in `backend/app/protected_storage/`, `frontend/.next-e2e/`.
- `server-deploy.sh` lists changed paths with rename detection: a renamed file's old path stays on the server (a stale `.tsx` could break the
  build); fix with `--no-renames` in a later task.

## Last test results (2026-12-05)

Backend full run after the fixes: 1457 passed / 18 skipped / 3 known failures (#33: `test_a2_audio_manager`, 2 × `test_teacher_exams`, local DB state).
The 4 audit failures were stale tests (new first-attempt rule; fixed in `test_goethe_a1`, `test_multilevel_groups`, `test_multilevel_premium`) plus a local
DB that needed `alembic upgrade head` (`a8c2d5f1e7b3`). Overlay 46: 1416 passed / 18 skipped.
