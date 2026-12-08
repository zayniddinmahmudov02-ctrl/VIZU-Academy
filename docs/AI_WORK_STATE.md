# AI work state (2026-12-07, overwrite each session)

## DEPLOYED today (owner asked each; none pushed to GitHub)

- **Overlay 82** Kreuzworträtsel part 2 "Frankreich Reise" (A2, 7 words, 10 cities) + M4A: migration `e7c2a5d9b1f4`, backup `pre-crossword2-20261207-134547`, backend restart 14:32, frontend `.next-b`.
- **Overlay 83** Coin Shop discount promo codes (owner: "deploy qil to'liq"): migration `f2c9a4e7d1b6` 15:06 (data only: 5 `PROMO` products 10 / 20 / 30 / 40 / 50 % = 250 / 500 / 650 / 800 / 1000 VC; the 30 / 40 % prices were chosen by the owner), backup `pre-promo-20261207-150057`, backend restart 15:06 (health 200, 0 tracebacks, new routes anonymous 401), frontend `.next-a` (`c1140b7d-20261207151346`, 15:19), pages 200 on both hosts, bots active. 0 shop orders, no code issued yet. Details `docs/VIZU_COIN.md`, module-registry 29, `current-state.md`.
- Promo code = personal, single-use COURSES `PromoCode` (assigned to the buyer, no expiry), applied by the VIZU Pay checkout on the already reduced offer price; refund disables an unused code (used = `PROMO_ALREADY_USED`). **Not covered:** course packages A1->B1 / A1->C1 (one product category per code; a "VIDEO" category would also touch the admin promo UI) and the Multilevel Premium.
- Lessons: (1) the restore check treats a shrinking `auth_rate_limit_events` (expired rows pruned live) as OK when the restored count equals the pre-dump count; (2) PowerShell variables are case-insensitive: `$B` (backup dir) and `$b` (an index) clashed and wrote `/var/backups/vizu/1391` into a script - the frontend step exited early without building.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-83).
2. Decide whether packages (A1->B1, A1->C1) should accept the shop promo codes (needs a "VIDEO" promo category + admin UI check).
3. Staff: enable VC courses per course when ready; watch rewards (Belohnungen -> history) and the reconciliation tab. Cash-out stays closed.
4. Kreuzworträtsel: upload an M4A background music in admin and check it on a real phone. No browser E2E exists for the new shop promo block.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- Grading queue check 2026-12-08 (`regrade_pending plan`, read-only, plan id `20b0bbb4463f`): nothing the AI may grade is waiting. 16 Modelltest sections are NEEDS_ADMIN (Super Admin decides, never AI) and 7 lesson Sprechen answers (4 tasks, 5 students, 21-49 days old) belong to tasks with AI evaluation OFF, so `request_reevaluation` answers 409 `AI_EVALUATION_DISABLED`: a teacher grades them (or the owner switches AI on for those tasks). Homework / teacher-exam / Schreiben queues are empty. Nothing was applied or deployed.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) stopped; no `.next-e2e`; `backend/uploads` removed. Deploy tooling of today: `D:\vz_tmp\work\fr_*` (overlay 82), `pr_*` (overlay 83).