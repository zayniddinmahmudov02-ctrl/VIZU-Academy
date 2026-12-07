# AI work state (2026-12-07, overwrite each session)

## Done: VIZU Coin (VC) is LIVE on production (overlay 79, 2026-12-07, owner: "deploy it full")

Details `docs/VIZU_COIN.md`, legal / operational open items `docs/VIZU_COIN_COMPLIANCE_READINESS.md`, module-registry 29, `current-state.md` (overlay row, backup `pre-vizucoin-20261207-042210`).
- Migration `b5e1c8a2d7f3` applied (22 `coin_*` tables, 7 reward rules **all inactive**); production alembic head = `b5e1c8a2d7f3`. Backend restarted 04:32, frontend slot `.next-a` (first build hit the known Turbopack font error, retry passed).
- Smoke OK: health 200, 0 tracebacks, every new student / admin API answers 401 anonymously, no transfer routes (404), new pages 200 on both hosts, Telegram bots untouched.
- Production money state: 0 ledger transactions, 0 VC issued, no packages, no shop products, 0 withdrawals, 0 high-risk permissions, users 543 (unchanged). One empty wallet was created lazily by a visitor.
- **Cash-out is CLOSED**: `COIN_CASHOUT_ALLOWED` / `COIN_LIVE_PAYOUT_ALLOWED` unset (= false, `.env` untouched), DB flags unset, readiness items unconfirmed, no rate, no payout method. Not part of this deploy and needs the owner's legal / payout decisions first.
- Before the deploy: full local backend suite 1792 passed / 3 known failures (known-issues #33), unit 166, E2E `vizu-coin.spec.ts` 18 passed, tsc + eslint clean. **Not pushed to GitHub** (owner pushes from GitHub Desktop).

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; server checkout = HEAD `c1140b7d` + LF overlays).
2. Staff: nothing is visible to students until packages / shop products are created and reward rules are activated (Admin → VIZU Economy); set the setting `purchase_instructions` before packages go on sale. Purchases are manual: a super admin approves each payment.
3. Cash-out: the eight readiness questions (legal classification, redemption rules, payout partner, KYC, AML, tax, terms, runbook) are unanswered; keep it closed.
4. Reward events not wired yet (`module_completed`, `course_completed`, `daily_login`, `test_first_attempt_pass`, …); no automatic payment provider (`docs/VIZU_COIN.md` "Known gaps").
5. Kreuzworträtsel items: background music upload, real-device check of sounds.

## Older open items

- Mistral key stored on the server but the account answers 402; NVIDIA key optional; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched).

## Local stack

Backend / frontend servers and the test PG :54329 (`D:\vz_tmp\pgtest2`) are stopped; `.next-e2e` deleted. Start commands: `.claude/rules/testing.md`.
