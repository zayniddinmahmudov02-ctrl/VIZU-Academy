# AI work state (2026-12-07, overwrite each session)

## Done locally (NOT deployed, NOT pushed): VIZU Coin (VC) economy

Details `docs/VIZU_COIN.md`, readiness / legal open items `docs/VIZU_COIN_COMPLIANCE_READINESS.md`, module-registry 29.
- Backend: `models/coin.py` (22 tables), migration `b5e1c8a2d7f3` (**local DBs only**; production head is still `a9d4e7c1b3f6`), `services/coin/*`, `api/coin/{student,admin}.py`, CLI `scripts/coin_permissions.py`.
- Frontend: `/wallet`, `/wallet/withdraw`, `/coin-shop` (student), `/admin/economy` (13 tabs, German), `features/coin/`, `economy-admin-service.ts`.
- Hard rules kept: nobody gets VC automatically (no backfill, reward rules seeded inactive); no user-to-user transfers; ledger immutable; prices / balances / rewards only server-side.
- **Cash-out stays CLOSED**: server locks `COIN_CASHOUT_ALLOWED` / `COIN_LIVE_PAYOUT_ALLOWED` = false, DB flags false, 8 readiness items unconfirmed, no rate, no payout method. API answers 403 `CASHOUT_DISABLED`, nothing reserved.
- No production access, no real payment, no real payout, no provider contacted (mocks in tests only).
- Tests: backend `test_coin_*` (8 files) + `test_route_protection` + `test_page_management`; frontend tsc / eslint clean, unit 166 pass; E2E `vizu-coin.spec.ts` 18 pass (desktop + Pixel 7). Full backend suite: see the final report.

## Open (needs the owner / staff)

1. Decide whether VIZU Coin goes to production at all: then backup + offline migration SQL review + deploy (owner's call; this task was local-only).
2. Staff: create reward rules / packages / shop products (all start inactive), set `purchase_instructions`, grant `ECONOMY_*` permissions via the CLI if ever needed.
3. Cash-out: answer the eight readiness questions (legal, payout partner, KYC, AML, tax, terms, runbook) before any activation; nothing in the code decides them.
4. Unwired reward events (`module_completed`, `course_completed`, `daily_login`, `test_first_attempt_pass`, …) and the missing automatic payment provider: `docs/VIZU_COIN.md` "Known gaps".
5. Kreuzworträtsel items from the previous session are unchanged (music upload, real device check; owner still has to push the tree from GitHub Desktop).

## Older open items

- Mistral key stored on the server but the account answers 402; NVIDIA key optional; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched).

## Local stack

Backend / frontend servers are stopped, `.next-e2e` deleted. Test PG :54329 (`D:\vz_tmp\pgtest2`) is stopped at the end of the session. Start commands: `.claude/rules/testing.md`.
