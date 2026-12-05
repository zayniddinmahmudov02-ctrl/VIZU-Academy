# AI work state (handoff)

Updated 2026-12-05. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

**AI Teacher + Ustozga Savol + Xarid qilish + Goethe A1 product + dashboard medals — implemented and tested LOCALLY, NOT deployed** (`module-registry.md` §25,
migration `c4e8f1a6d2b9`, additive: 4 new tables). Production still = overlay 49 (head `b9d3e6a2f8c4`, HEAD `c1140b7d` + overlays). Deploy only on the owner's word
(standing authorization 2026-11-29 covers finished, tested changes — but this one needs the decisions below first). **Never restart / build during a live video lesson or exam.**

Deployment plan (nothing run): backup + restore check → `alembic upgrade b9d3e6a2f8c4:c4e8f1a6d2b9 --sql` (4 `CREATE TABLE` + indexes, preview in
`D:\vz_tmp\work\c4e8f1a6d2b9_preview.sql`) → `alembic upgrade head` → restart `vizu-backend` → `deploy-frontend.sh` → smoke (new pages 200, anonymous 401 on
`/ai-teacher/usage`, `/teacher-questions/usage`, `/teacher/questions`, `/vizu-pay/goethe-a1`). Rollback: frontend `active.env.prev`; code = previous overlay; migration downgrade
only manually (drops the 4 tables = loses AI chat history / teacher questions). New env names (all optional): `AI_TEACHER_BASE_URL`, `AI_TEACHER_API_KEY`, `AI_TEACHER_MODEL`
— empty = the existing Gemini key; without any provider the AI Teacher answers 503 and consumes no quota.

## Waiting for the owner

0. Decisions: (a) go-ahead to deploy; (b) AI provider for the AI Teacher (Gemini key already on the server, or OmniRoute settings); (c) sidebar naming: the new entry is
   "Kauf-Center / Xarid markazi" because "Angebote" (`/angebote`) already shows "Xarid qilish" in Uzbek and e2e specs depend on it — rename / merge if wanted;
   (d) Goethe A1: 29 000 UZS separate purchase AND free with the A1 course (A1 course price is 49 000, decided 2026-12-01) — confirm both stay;
   (e) the Super Admin is the only "admin" for question assignment / statistics (ADMIN role has no Teacher Panel access); (f) video courses have no thumbnails in the
   database: the list shows a level tile.
1. Push from GitHub Desktop (git is not available to Claude); then `server-deploy.sh --check`.
2. Older items: Goethe A1 real AI grading + Hören audio of Modelltest 1; 58 VIZU-written A2 translations; Cloudflare HTTP/3 off; B1 Hören audio; Sprechen historical rescore
   `apply --confirm d10d13fd051b` (known-issues #39); GitHub Actions auto-deploy secrets (`docs/github-auto-deploy.md`); audit approvals (SSH hardening, open ports, journald).

## Notes

- Local leftovers (gitignored): `backend/uploads/` (68 test files), test files in `backend/app/protected_storage/`. :8000 / :3000 stopped and `.next-e2e` deleted 2026-12-05.
- Tests use `sessionmaker(expire_on_commit=False)` like the app now (`test_teacher_questions`): a default session hid a stale `replies` list in the reply response.
- `vizu_gcr_mig` was recreated 2026-12-05 (TooManyColumns); recreate again when migration tests fail with it.
- E2E seed for the new spec: `D:\vz_tmp\work\tm_e2e_seed.py` (admin, `tm-teacher`); the AI provider is not configured locally on purpose.

## Last test results (2026-12-05)

Backend: new suites 14 + 13 + 1 + 7 pass; final full run **1500 passed, 18 skipped, 3 failed** — the 3 known failures (#33) unchanged. Frontend: tsc clean, eslint clean
on changed files (2 errors in untouched `use-vizu-pay.ts`, `receipt-viewer.tsx`), unit 141 / 141, build `.next-e2e` ok. E2E final run (learning-assist, dashboard-*,
global-search, desktop + Pixel 7): **34 passed, 18 skipped, 0 failed**. Not run live: a real AI answer (no provider configured locally).
