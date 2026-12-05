# AI work state (handoff)

Updated 2026-12-05. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

**AI Teacher + Ustozga Savol + Kauf-Center + Goethe A1 product + dashboard medals — DEPLOYED 2026-12-05 (overlay 52)** (`module-registry.md` §25, migration
`c4e8f1a6d2b9`, 4 new tables). Production: head `c4e8f1a6d2b9`, frontend slot `.next-b`, backup `/var/backups/vizu/pre-ai-teacher-20261205-172233`
(restore check 185 tables 0 differing). Server checkout = HEAD `c1140b7d` + overlays up to 52; origin/main holds the local tree from before the audit fixes
(owner push pending for 3 files). **Never restart / build during a live video lesson or exam** (the restart waited ~70 min for a quiet moment on 2026-12-05).

**Local, NOT deployed (owner 2026-12-05/06):** (1) "Xarid qilish / Angebote" removed from the system: sidebar entry gone, `/angebote` and `/vizu-pay` now redirect to
`/purchases/video-courses` (query kept, old notification links work), every in-app link points there directly, `vizu-pay-page.tsx` deleted; the Video-Kurslar tab took over the
old page's content (status + promo code, price request, request list, order history, `?offer=` checkout; testids `offer-buy` / `offer-duration` / `offer-later-note` /
`offer-coming-soon`); admin `/admin/angebote` (price management) untouched. (2) The sidebar has NO purchase entry: Xarid markazi = dashboard hub tile (`/purchases`); "Medallar"
(`/achievements`) sits where Angebote was. (3) AI Teacher saves every question — prompt-injection refusals too (`_save_exchange`); refused pairs stay out of the model
context, earlier student turns are wrapped as untrusted (`_recent_turns`); only a failed request (AI not reached) is not saved; "Clear" still deletes on the student's click.
Tests: backend `test_ai_teacher` 15 pass; tsc / eslint / unit 141 clean; E2E purchase, lesson-gating, dashboard-nav / -layout, learning-assist, global-search, course-access-expiry,
multilevel-premium (promo) all pass; `enrollment-invites` video-lesson test fails locally only (503: no LiveKit locally). Deploy = frontend overlay + ONE backend file
(`services/ai_teacher/service.py`, needs a backend restart → quiet-moment wait). The earlier install attempt (`oc53_*`, 6 files) was blocked by the permission classifier: needs
the owner's word, then rebuild the file list (≈ 25 frontend files + 1 backend file, 1 deletion) before staging.
**Gemini key:** production already has `GEMINI_API_KEY` (the AI Teacher uses it). The owner will hand over a key when one is needed — ask for it (never paste / print it; a DPAPI file
like `~\.omniroute-secure\api-key.dpapi`, read into an env var per command).
Audit fixes shipped in overlay 52: 100-message cap per question thread (`THREAD_FULL`, `service.THREAD_MAX`), student attachments excluded from the media
"unreferenced files" report (they live in `lesson-listening/teacher-questions/`).

Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend` (`.next-a` kept); code = overlay originals
`overlay-originals.tar` in the backup dir; migration downgrade only manually (drops the 4 tables = loses AI chat history / teacher questions).

## Waiting for the owner

0. Check the AI Teacher once as a real student (no test user was created on production): provider = the server's existing Gemini key (`AI_TEACHER_BASE_URL` empty).
   If a quota / 503 problem shows up, the student sees "not counted" and loses no question. OmniRoute: set `AI_TEACHER_BASE_URL/API_KEY/MODEL` in `backend/.env`.
1. Decisions still open: (a) sidebar naming — the new entry is "Kauf-Center / Xarid markazi" because "Angebote" already shows "Xarid qilish" in Uzbek;
   (b) Goethe A1 stays both a separate 29 000 UZS purchase and free with the A1 course (A1 price 49 000); (c) the Super Admin is the only one who assigns questions /
   reads statistics (ADMIN has no Teacher Panel access); (d) video courses have no thumbnails: level tile.
2. Push the local tree from GitHub Desktop (git is not available to Claude); then `server-deploy.sh --check`.
3. Older items: Goethe A1 real AI grading + Hören audio of Modelltest 1; 58 VIZU-written A2 translations; Cloudflare HTTP/3 off; B1 Hören audio; Sprechen historical rescore
   `apply --confirm d10d13fd051b` (known-issues #39); GitHub Actions auto-deploy secrets (`docs/github-auto-deploy.md`); audit approvals (SSH hardening, open ports, journald).

## Notes

- Local leftovers (gitignored): `backend/uploads/` (68 test files), test files in `backend/app/protected_storage/`. Local services stopped, `.next-e2e` deleted.
- `vizu_gcr_mig` was recreated 2026-12-05 (TooManyColumns); recreate again when migration tests fail with it.

## Last test results (2026-12-05)

Backend full run **1500 passed, 18 skipped, 3 failed** (the 3 known #33); after the audit fixes `test_teacher_questions` + related suites green (only #33 fails).
Frontend: tsc clean, eslint clean on changed files, unit 141 / 141, build ok. E2E (learning-assist, dashboard-*, global-search, desktop + Pixel 7): 34 passed,
18 skipped, 0 failed. Server after install: 43 unit tests OK (20 skipped: DB), production smoke: new pages 200 on both hosts, 6 new APIs 401 anonymous, health 200,
0 backend errors, `nano_bot` / `telegram-cours2026` active. Not run live: a real AI answer.
