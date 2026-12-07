# AI work state (2026-12-07, overwrite each session)

## Done LOCALLY, NOT deployed, NOT pushed: VIZU Wallet & VC economy extension (owner spec, local-only rule)

Details `docs/VIZU_COIN.md` ("Official reward table", "VC for courses", Shop), module-registry 29, migration `d4b7f1a9c6e2` (local DBs only; production head is still `b5e1c8a2d7f3`).

- Backend: official reward table (11 rules seeded INACTIVE), trackers in `services/coin/activity.py`, VC course purchase `course_vc.py`, cosmetics shop + image upload, new student / admin routes (api-registry).
- Frontend: header wallet chip, dashboard widget, 3-tab `/wallet` (Balans / Qanday ishlaydi? / Shop), `/coin-shop` redirects to `/wallet?tab=shop`, admin: official-rules switch, reward history, VC courses, product style + image upload, rewards CSV.
- Tests: `test_wallet_economy`, `test_wallet_economy_migration`, E2E `wallet-economy.spec.ts` (+ `vizu-coin`, `dashboard-layout`: 51 passed, 13 skipped), `coin-cosmetics` unit test; tsc + eslint clean.
- Untested: lesson-video / Modelltest / Shashka / Battle rewards beyond hook level; music heartbeat and film / book client flows in a browser (no ffmpeg locally); no real payment provider.

## Open (needs the owner / staff)

1. Deploy the wallet extension only on the owner's word (backup, migration review); then staff switch the official rules on (Admin → VIZU Economy → Belohnungen) and enable VC courses.
2. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 79, 80 and this work).
3. Cash-out: the eight readiness questions are unanswered; keep it closed.
4. Kreuzworträtsel: background music upload, real-device check of sounds.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) stopped after the last run. No `.next-e2e` kept.
Deployed earlier today: overlay 79 (VIZU Coin), overlay 80 (Online Kurslar free places) — see `current-state.md`.
