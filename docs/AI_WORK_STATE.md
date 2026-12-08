# AI work state (2026-12-08, overwrite each session)

## DEPLOYED today (owner asked each; none pushed to GitHub)

- **Overlay 82** Kreuzworträtsel part 2 "Frankreich Reise" (A2, 7 words, 10 cities) + M4A: migration `e7c2a5d9b1f4`, backup `pre-crossword2-20261207-134547`, backend restart 14:32, frontend `.next-b`.
- **Overlay 83** Coin Shop discount promo codes (owner: "deploy qil to'liq"): migration `f2c9a4e7d1b6` 15:06 (data only: 5 `PROMO` products 10 / 20 / 30 / 40 / 50 % = 250 / 500 / 650 / 800 / 1000 VC; the 30 / 40 % prices were chosen by the owner), backup `pre-promo-20261207-150057`, backend restart 15:06 (health 200, 0 tracebacks, new routes anonymous 401), frontend `.next-a` (`c1140b7d-20261207151346`, 15:19), pages 200 on both hosts, bots active. 0 shop orders, no code issued yet. Details `docs/VIZU_COIN.md`, module-registry 29, `current-state.md`.
- Promo code = personal, single-use COURSES `PromoCode` (assigned to the buyer, no expiry), applied by the VIZU Pay checkout on the already reduced offer price; refund disables an unused code (used = `PROMO_ALREADY_USED`). **Not covered:** course packages A1->B1 / A1->C1 (one product category per code; a "VIDEO" category would also touch the admin promo UI) and the Multilevel Premium.
- Lessons: (1) the restore check treats a shrinking `auth_rate_limit_events` (expired rows pruned live) as OK when the restored count equals the pre-dump count; (2) PowerShell variables are case-insensitive: `$B` (backup dir) and `$b` (an index) clashed and wrote `/var/backups/vizu/1391` into a script - the frontend step exited early without building.

## DEPLOYED 2026-12-08 (owner: "deploy qil"; not pushed)

- **Overlay 84 New Year penguin** behind the dashboard Werbung banner (owner spec, frontend only, no migration / backend restart): `new-year-penguin.tsx` + `.module.css`, wrapper in `advertisement-banner.tsx`, headroom `sm:mt-16` in `dashboard/page.tsx`, i18n `dashboard.newYearPromo*`, E2E `new-year-penguin.spec.ts`. SVG + CSS (no image / video generator was available). **Overlay 85** (owner: phones too): 76 px penguin below 640 px, two-line promo, headroom `mt-[68px]`. Backups `pre-penguin-20261208-150238` / `pre-penguin2-20261208-154213`, frontend slot `.next-a` (`c1140b7d-20261208154611`, 15:51), pages 200 on both hosts, health 200, 0 tracebacks, bots active. Tests: tsc / eslint clean, unit 169 pass, local build, E2E desktop + mobile + dashboard-layout / nav pass. Open decisions: end date for the promo, keep or drop the 64-68 px headroom.
## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-83).
2. Decide whether packages (A1->B1, A1->C1) should accept the shop promo codes (needs a "VIDEO" promo category + admin UI check).
3. Staff: enable VC courses per course when ready; watch rewards (Belohnungen -> history) and the reconciliation tab. Cash-out stays closed.
4. Kreuzworträtsel: upload an M4A background music in admin and check it on a real phone. No browser E2E exists for the new shop promo block.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- **Grading run 2026-12-08 (owner: "baholab chiq")**: root cause of the 16 "waiting" Modelltest sections = the Schreiben table had two gaps (raw 16.6-22.0 and 0-5.5, left out in 2026-11-28 because the upload was unreadable; the AI never invents a score for them). Owner chose "fill both with the table's own pattern": +1 point per 0.5 raw (0.1-0.5 -> 10 ... 5.1-5.5 -> 20, 16.6-17.0 -> 43 ... 21.6-22.0 -> 53), raw exactly 0 stays 0 (like the Speaking table). Saved through `exam.update_settings` (audited, scale `UZ-MULTILEVEL-2026-11-28+custom-ee4ddd08`, 67 rows, no gap left): 13 Schreiben sections converted, 12 attempts became GRADED + 12 results notifications; 1 Sprechen with an unheard recording re-run by the AI (raw 10.5 -> 42, B1); 1 Schreiben (1-word answer the teacher scored 0 in the old review) = Super Admin override 0 + notification; 1 expired section of an exam still in progress converted (20). The old Lesen score 11 -> 21 of one attempt came from the official Lesen table (raw 5/35). Backups + before-rows: `/var/backups/vizu/regrade-20261208/`. Still open: 7 lesson Sprechen answers whose tasks have AI evaluation OFF (teacher grades them, or the owner switches AI on). The pattern values are not the official rows: replace them in Admin -> Multilevel settings when the official numbers are known (a new table re-scores everything).
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) stopped; no `.next-e2e`; `backend/uploads` removed. Deploy tooling of today: `D:\vz_tmp\work\fr_*` (overlay 82), `pr_*` (overlay 83).