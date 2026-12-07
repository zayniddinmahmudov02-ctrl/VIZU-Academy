# AI work state (2026-12-07, overwrite each session)

## DEPLOYED (overlay 82, 2026-12-07, owner: "to'liq deploy qil ruxsat beraman"): Kreuzworträtsel part 2 "Frankreich Reise" + M4A

Backup `pre-crossword2-20261207-134547`, migration `e7c2a5d9b1f4` 13:53 (20 rooms / 130 words, 10 part-2 rooms published with stored layouts), frontend slot `.next-b` (`c1140b7d-20261207142406`, 14:30), backend restart 14:32 after a ~40 min wait for a quiet window (health 200, 0 tracebacks, new routes anonymous 401, bots active). Not pushed to GitHub. Details `docs/GAMES_CROSSWORD.md`, module-registry 28, `current-state.md`.

## BUILT LOCALLY, NOT DEPLOYED: Coin Shop discount promo codes (owner request: 10 / 20 / 30 / 40 / 50 % = 250 / 500 / 650 / 800 / 1000 VC)

- 30 % and 40 % prices were not given; the owner chose 650 / 800 VC.
- Migration `f2c9a4e7d1b6` (down `e7c2a5d9b1f4`, data only: 5 `PROMO` products). `shop._issue_promo_codes` issues a personal single-use COURSES `PromoCode` per unit; the existing checkout applies the percentage on the already reduced offer price. `GET /coin-shop/my/promo-codes`; shop tab "Mening promo kodlarim" + copy; refund disables an unused code, a used one is refused (`PROMO_ALREADY_USED`). Docs: `docs/VIZU_COIN.md`, module-registry 29, api-registry, database-map, recent-changes.
- Not covered on purpose: course packages A1->B1 / A1->C1 (one product category per code; a "VIDEO" category would touch the admin promo UI) and the Multilevel Premium.
- Tests: `test_coin_shop_promo` + `_migration` pass; related coin / wallet / route_protection / page_management / promo_code_rules / promo_free_access = 216 passed; `tsc` + `eslint` clean on the changed files; unit 169. No E2E for the new shop block yet.
- To release: take the file list = changed files since overlay 82 (shop.py, admin.py, student.py, models/coin.py, migration, 2 test files, `shop-view.tsx`, `coin-service.ts`, `coin-translations.ts`), same tooling as overlay 82 (`D:\vz_tmp\work\fr_*`: `fr_stage.py`, `fr_10_install.sh`, `fr_20_migrate_restart.sh`, `fr_30_front.sh`), fresh server inventory first.

## Open (needs the owner / staff)

1. Say "deploy" to release the promo codes (SSH needs the owner's go-ahead in this session; the first attempt for overlay 82 was blocked until the owner said so).
2. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-82).
3. Staff: enable VC courses per course when ready; watch rewards (Belohnungen -> history) and the reconciliation tab. Cash-out stays closed.
4. Kreuzworträtsel: upload an M4A background music in admin and check it on a real phone.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) stopped at the end of the session; no `.next-e2e`; `backend/uploads` removed.
