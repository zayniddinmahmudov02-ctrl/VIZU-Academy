# VIZU Coin (VC) – virtual economy

Status 2026-12-07: **deployed to production (overlay 79, owner: "deploy it full"), not pushed to GitHub.** Migration `b5e1c8a2d7f3` (22 `coin_*` tables, 7 inactive reward rules) is applied; backup `pre-vizucoin-20261207-042210`.
Production holds 0 ledger transactions and no packages / products; staff create those (inactive until activated). No real payment, no real payout, no provider contacted.

**Cash-out is closed.** `CASHOUT_ENABLED` / `CASHOUT_LIVE_PAYOUT_ENABLED` are the DB flags `cashout_enabled` / `cashout_live_payout_enabled` (default `false`) and the server locks
`COIN_CASHOUT_ALLOWED` / `COIN_LIVE_PAYOUT_ALLOWED` (`core/config.py`, default `false`). **User-to-user transfers do not exist** (no route, no ledger type, tested).

## Concepts

- VC is an integer unit of account; the fiat reference is UZS. A student starts with **0 VC**: nobody receives VC automatically, there is no backfill.
- Every balance is split by origin: **EARNED** (rewards), **PURCHASED** (bought packages), **PROMO** (promotional / bonus). Reserved amounts (`RES_*`) are held for a cash-out request.
- Spending order in the shop: PROMO → EARNED → PURCHASED.
- Existing paid products (courses, Goethe A1, Multilevel) cannot be bought with VC.

## Ledger (`services/coin/ledger.py`)

Double entry: `coin_ledger_transactions` + `coin_ledger_entries` (debit / credit legs of equal sum). Checked in the service and by a deferred DB constraint trigger. Triggers make transactions,
entries and `coin_audit_logs` immutable. A correction is a `REVERSAL` / `REFUND` transaction (`reversal_of`, unique). User accounts have a cached balance with `CHECK >= 0`, locked in id order;
system accounts (`ISSUE_*`, `SHOP`, `REDEEMED`, `FEES`, `EXPIRED`) have none. `ledger.post()` is idempotent (unique key) and flushes only; the caller commits.
Types: `EARN_REWARD, PURCHASE, PURCHASE_BONUS, PROMOTIONAL_CREDIT, ADMIN_CREDIT, SPEND, REFUND, ADMIN_DEBIT, REDEMPTION_REQUEST/RESERVE/RELEASE/PAID/FEE, REVERSAL, EXPIRATION`.
User ids in coin tables are plain UUIDs without a foreign key (history survives user deletion).

## Rewards (`rewards.py`, `hooks.py`)

Admin-configured rules (`coin_reward_rules`): event type, amount, level, minimum score, daily / weekly / monthly / total limits (Tashkent UTC+5), date window, priority, repeatable.
One reward per (user, event type, event reference) ever; the best matching rule wins. The seven seeded rules are **inactive**. Hooks run inside the caller's transaction in a savepoint and swallow errors,
so a reward failure never breaks a lesson, test or game. Wired events: `lesson_completed`, `test_completed` (skill tests and Multilevel; carries the score and level, so a rule can require a minimum score) and `test_perfect`,
`crossword_room_completed`, `crossword_completed`, `battle_victory`, `medal_earned`, `streak_7`, `streak_30`.
**Not wired (documented gaps):** `module_completed`, `course_completed`, `learning_path_completed`, `test_score`, `test_first_attempt_pass`, `daily_login`, `game_achievement`, `tournament_achievement`,
`challenge_completed`, `campaign` (the types exist for rules and previews; no code fires them yet).
Tests and Multilevel attempts can be repeated, so staff should set a daily limit on those rules.

### Official reward table (migration `d4b7f1a9c6e2`, deployed 2026-12-07 as overlay 81)

Display rate: 1 VC = 100 UZS (`config.VC_TO_UZS`, shown only as a reference value, **not** a cash-out promise). Eleven official rules are seeded **inactive** (rule code = event type);
staff switch them on in one click (Admin → VIZU Economy → Belohnungen → "Alle offiziellen Regeln einschalten", `POST /admin/economy/reward-rules/official`) and can edit every amount.
`GET /coin/rewards` feeds the "Qanday ishlaydi?" tab. Every reward is decided on the server; the client only reports positions.
Server-side trackers (`services/coin/activity.py`, table `coin_activity_progress`): `trusted_seconds` credits min(advance, elapsed) only when the gap is within the limit
(song 45 s, film / video 90 s), so seeking or a forged position earns nothing; one music progress row per user; daily login and the 7-day streak use the Tashkent day (`POST /wallet/daily-visit`);
dictionary = distinct words (10 words = 1 unit, 20 / min throttle); a book page counts after `book_page_min_seconds`; films pay at ≥ 95 %, lesson videos at ≥ 90 %.
Also wired: games (checkers rated and not abandoned, Battle ranked normal), Modelltest section close, purchase rewards (reversed on refund through `rewards.reverse_event`).
No VC for online lessons, live lessons, private tutoring, teacher payments or Mock Tests. Nobody starts with VC.

## Purchases (`purchases.py`)

Packages (`coin_packages`) are priced only on the server. Manual gateway: the student creates an order, sends a payment note (`AWAITING_REVIEW`), a **super admin** approves → PURCHASED VC for the package amount
plus a PROMO bonus. Automated providers plug into `vizu_pay.gateways.GATEWAYS`; none is registered, so a provider request returns 404 `PAYMENT_PROVIDER_NOT_CONFIGURED`.
Callbacks (`POST /coin/webhooks/{provider}`, `/coin/payout-webhooks/{provider}`) are public and signature-verified, deduplicated in `coin_payment_events`, and check amount, currency and gateway.
Payment instructions shown to students come from the setting `purchase_instructions`. "Promotions" are promo grants in the wallet detail (no separate section).

## Shop (`shop.py`)

Products (`coin_shop_products`) with stock, per-user limit, date window, delivery `INVENTORY` (automatic, equip later) or `MANUAL` (admin fulfils). The purchase locks the product row, checks stock / limits,
books the spend and delivers in one transaction; a delivery failure rolls the debit back and records a `FAILED` order. Idempotency key `user.id:client_key`.
Cosmetics: 7 BACKGROUND products (30 VC) and 8 FRAME products (10 VC), `per_user_limit` 1, seeded by the migration. `delivery_payload.style` holds validated tokens only (hex colours, bounded numbers, never raw CSS);
`frontend/src/features/coin/lib/cosmetics.ts` re-validates. Equipped items: `GET /coin-shop/my/equipped` (header avatar, profile). Product images: `POST /admin/economy/shop/image`
(extension + MIME + real content, re-encoded to WebP, random name, `app/protected_storage/coin-shop`), public `GET /coin-shop/image/{name}`.

### Discount promo codes for video courses (category PROMO, migration 2c9a4e7d1b6)

Five shop products (owner prices): 10 % = 250 VC, 20 % = 500 VC, 30 % = 650 VC, 40 % = 800 VC, 50 % = 1000 VC (delivery_payload.discount_percent, validated 1..90; admin cannot save another value). Buying one (quantity = number of codes) issues
a personal PromoCode of the existing promo system: PERCENT, max_uses 1 / max_uses_per_user 1, category COURSES with no level list (= every single course level A1-C1), ssigned_user_id = the buyer (nobody else can use it), ACTIVE at once
(code = VC<percent>-XXXXXXXX, no expiry, eview_note = coin_shop_order:<order id>). The checkout (izu_pay) takes the percentage from the offer's current sale price, i.e. on top of the already reduced price. Nothing goes to the inventory.
GET /coin-shop/my/promo-codes lists the student's own codes (available / used / disabled); the UI shows them in the Shop tab with a copy button. Refund of the order disables an unused code and is refused (409 PROMO_ALREADY_USED)
once the code paid for a course. A delivery failure (invalid percentage, no unique code) rolls the VC back. **Not covered:** course packages (A1->B1, A1->C1) - the promo system keeps one product category per code; the Multilevel Premium and Modelltests.

### VC for courses (`course_vc.py`, table `coin_vc_offers`)

Only Angebote offers that staff enabled (Admin → Shop → VC-Kurse, `PUT /admin/economy/vc-courses/{code}`) can be bought with VC; price = ceil(sale price / 100) VC. `POST /coin/vc-courses/{code}/purchase`
needs `confirm: true` and an idempotency key. The order is APPROVED with gateway `vizu_coin` and amount 0, the SPEND goes to the system account `COURSES`; debit and order are atomic. A refund returns the VC. **Closed since 2026-12-09** (`FULL_VC_PAYMENT_ALLOWED = False`: `purchase` answers `FULL_VC_PAYMENT_NOT_ALLOWED`, `list_offers` is empty); the old code stays behind the constant.

### Part payment at checkout (`checkout.py`, 2026-12-09, local only, migration `a3d8f5b2c7e1`)

Every paid checkout (course offers, Multilevel Premium, Goethe A1) accepts `vc_amount`. Limit = floor(amount due after promo / medal x 50 %) / 100 VC; the server refuses more (422 `VC_LIMIT_EXCEEDED`), so at least 50 % is always paid in UZS.
The VC debit lives in the order's transaction (key `order-vc:<order id>`) and is returned (REFUND reversal, idempotent) when the order is rejected / failed / cancelled / expired / refunded. Settings `checkout_vc_enabled`
and `checkout_vc_max_percent` (0..50) in the economy admin; constants `CHECKOUT_VC_MAX_PERCENT`, `FULL_VC_PAYMENT_ALLOWED`, `PROFILE_COSMETICS_IN_SHOP` (config.py) are not admin-changeable.
`GET /coin-shop/catalog` lists the educational products (UZS price, VC price, 50 % limit, status), `GET /coin-shop/my/products` the bought / active ones (UI `/my-products`). Profile frames / backgrounds are no longer sold (rows kept).
Not covered: books (Medien), online / teacher courses, Wortschatz; PROMO discount-code products still exist (owner decision open); the 20 VC purchase reward still pays on part-paid orders (reversed on refund).

## Cash-out (`settings.py`, `redemption.py`, `payout.py`) – closed by default

Open only when **all** hold: server lock `COIN_CASHOUT_ALLOWED`, DB flag `cashout_enabled`, no maintenance / outside window, complete configuration (rate, limits, methods, categories, terms, processing time)
and all eight readiness items confirmed. Live payout additionally needs `COIN_LIVE_PAYOUT_ALLOWED` + `cashout_live_payout_enabled`.
The two flags change only through `POST /admin/economy/cashout/activate` and `/cashout/live/activate` (SUPER_ADMIN **and** an explicit `coin_admin_permissions` row `ECONOMY_CASHOUT_ACTIVATE`,
typed phrase `ENABLE CASHOUT` / `ENABLE LIVE PAYOUT`, written reason); the settings endpoint refuses them (403 `USE_ACTIVATION_ENDPOINT`). Switching off is always allowed.
High-risk permissions (`ECONOMY_CASHOUT_ACTIVATE`, `_REVIEW`, `ECONOMY_WALLET_ADJUST`, `ECONOMY_KYC_VERIFY`) are granted only by the CLI `python -m app.scripts.coin_permissions`.
While closed the withdrawal API answers 403 `CASHOUT_DISABLED` before reading anything, so **no VC is ever reserved**.
When open: eligibility by VC origin (earned / purchased / promotional switches), reserve by origin, fee in VC (basis points rounded up + fixed), net × rate → UZS rounded down to 2 decimals, throttle 3 requests / 10 min,
lifecycle `PENDING → UNDER_REVIEW → APPROVED → PROCESSING → PAID` (or `REJECTED / CANCELLED / FAILED`, reserve released), payout through the `PayoutProvider` interface (`ManualBankProvider` by default; a mock exists only in tests),
one open payout attempt per request (partial unique index), `PAID` books `REDEMPTION_FEE` + `REDEMPTION_PAID` consuming the reserve.

## Fraud, reconciliation, audit

`fraud.py` writes **signals only** (`coin_risk_flags`), never blocks automatically. `reconcile.run` checks that every transaction balances and every cached balance equals its entries
(`coin_reconciliation_runs`). Every admin action writes `coin_audit_logs` (immutable).

## Endpoints and UI

Student: `/wallet` (3 tabs `?tab=balance|how|shop`: Balans, Qanday ishlaydi?, Shop; header chip + dashboard widget), `/wallet/withdraw` (closed notice only while disabled), `/coin-shop` (redirects to `/wallet?tab=shop`); APIs `/wallet/*`, `/coin/*`, `/coin-shop/*`. Admin: `/admin/economy` (13 tabs: Übersicht, Wallets, Transaktionen,
Belohnungen, VC-Pakete, Zahlungen, Shop, Auszahlungen, Cash-out-Konfiguration, Betrugssignale, Abstimmung, Berichte, Audit-Log), API `/admin/economy/*` (`docs/ai-context/api-registry.md`).
Roles: read = SUPER_ADMIN / ADMIN / PAYMENT_MANAGER; manage (rules, packages, products, promo, wallet status, flags) = SUPER_ADMIN / ADMIN; everything involving money movement, KYC, settings,
cash-out and audit = SUPER_ADMIN (plus the explicit permission for the high-risk ones).

## Tests

Backend `tests/test_coin_{ledger,rewards,purchases,shop,cashout,security,migration,integration}.py` (mocked providers, no real payment / payout), `test_route_protection`, `test_page_management`.
E2E `e2e/tests/vizu-coin.spec.ts` (desktop + Pixel 7: empty wallet, shop, closed cash-out page, API refusal, no transfer route, admin page, guarded flag).
Economy extension: `tests/test_wallet_economy.py`, `test_wallet_economy_migration.py`, E2E `e2e/tests/wallet-economy.spec.ts`, unit `tests/unit/coin-cosmetics.test.mjs`.

## Known gaps / not done

- Economy extension is deployed (overlay 81, not pushed); the 14 official rules were switched on in production on 2026-12-07 12:08 (owner's request; audited, one-click off in Belohnungen); the 4 older example rules stay off. VC courses and cash-out stay closed. Lesson-video, Modelltest, Shashka / Battle rewards are tested at hook level only (no full game / exam run);
  the music heartbeat and film / book / video client flows have no browser E2E (ffmpeg missing locally); the search index still points to `/coin-shop` (redirect).
- Unwired reward events (above, minus `daily_login`, `streak_7`, game and purchase events now wired); no automatic provider (manual gateway only); no real payout provider; no expiration job (type exists, nothing schedules it).
- Notifications use the existing notification table for confirmed backend events only; no e-mail / SMS.
- Legal, tax, KYC and AML questions are open: `docs/VIZU_COIN_COMPLIANCE_READINESS.md`.
- Before any deploy: backup, offline migration SQL review, owner decision on rules / packages / products (all start inactive), decision whether to ever activate cash-out.
