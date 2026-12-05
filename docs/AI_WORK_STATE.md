# AI work state (handoff)

Updated 2026-12-05. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

**Everything is DEPLOYED (2026-12-05/06, overlays 52 + 54)** — AI Teacher, Ustozga Savol, Xarid markazi, Goethe A1 product, medals; migration `c4e8f1a6d2b9` (head). Production:
frontend slot `.next-a`, backup `/var/backups/vizu/pre-xarid-ai-saved-20261205-203916` (189 tables 0 differing). Server checkout = HEAD `c1140b7d` + overlays up to 54; origin/main
still lacks the overlay-54 files (owner push pending). **Never restart / build during a live video lesson or exam** unless the owner says so (2026-12-06: "hech narsani kutma").

Overlay 54 (owner): "Xarid qilish / Angebote" is gone — `/angebote` + `/vizu-pay` redirect to `/purchases/video-courses` (query kept), the Video-Kurslar tab holds the old page's
content (status + promo, price request, request list, order history, `?offer=` checkout), no purchase entry in the sidebar (Xarid markazi = dashboard hub tile), "Medallar"
(`/achievements`) in the old slot; admin `/admin/angebote` (prices) stays. AI Teacher saves every question incl. refused ones (`_save_exchange`); refused pairs never go back to
the model (`_recent_turns`); only a failed request is not saved; "Clear" still deletes on the student's click. Real AI answers verified locally with the owner's key file
(`~\.gemini-secure\api-key.dpapi`, memory `gemini-key-dpapi-file`); production uses its own `GEMINI_API_KEY`.
Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend` (`.next-a` kept); code = overlay originals
`overlay-originals.tar` in the backup dir; migration downgrade only manually (drops the 4 tables = loses AI chat history / teacher questions).

## Waiting for the owner

0. Check the AI Teacher once as a real student (no test user was created on production): provider = the server's existing Gemini key (`AI_TEACHER_BASE_URL` empty).
   If a quota / 503 problem shows up, the student sees "not counted" and loses no question. OmniRoute: set `AI_TEACHER_BASE_URL/API_KEY/MODEL` in `backend/.env`.
1. Decisions still open: (a) — (settled 2026-12-06: no sidebar entry for the purchase center, dashboard tile only);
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
