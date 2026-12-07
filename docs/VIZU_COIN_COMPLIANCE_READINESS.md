# VIZU Coin – compliance and operational readiness

Status 2026-12-07. **This document draws no legal conclusion.** It lists what the platform does technically, which questions must be answered by qualified people **before** cash-out may be
activated, and which switches stay closed until then. Nothing here is legal, tax or financial advice, and nothing in it has been confirmed by an adviser, a regulator or a bank.

## 1. What is technically in place

| Area | Behaviour in the code |
|---|---|
| Cash-out | Closed by default. Needs a server lock (`COIN_CASHOUT_ALLOWED`), the DB flag, complete configuration and all eight checklist items. Live payout needs a second lock and flag. |
| Activation | Super admin + a separate explicit high-risk permission + typed phrase + written reason, all audited. Closing is always possible. |
| VC origin | Balances are kept as EARNED / PURCHASED / PROMO. Each origin has its own cash-out switch (all off by default), so a rule such as "only earned VC" is a setting, not a code change. |
| Transfers | User-to-user transfers do not exist (no route, no ledger type). |
| Ledger | Double entry, immutable rows, reversal by counter-booking, reconciliation run, audit log of every admin action. |
| Student data | No automatic VC for existing users, no backfill. Prices only from server-side packages. |
| KYC / payout account | Wallet KYC status and payout-account verification are manual staff decisions (high-risk permission). No identity data is collected by the platform beyond the payout account fields the student enters. |
| Fraud | Signals only (reward velocity / volume, failed purchases, many withdrawal requests, payout account shared by several users). No automatic punishment; a human decides. |
| Payments | Manual gateway only. No payment provider and no payout provider is configured; none was contacted. |

## 2. Open questions (owner / counsel / finance – not answered by this project)

These are exactly the eight readiness items in Admin → VIZU Economy → Cash-out-Konfiguration. They start **unconfirmed**; confirming one is itself a high-risk, audited action.

1. **Legal classification of VIZU Coin** in Uzbekistan (for example loyalty points, prepaid value, electronic money, or something else) and any licence or registration it implies. Not decided.
2. **Which VC categories may be redeemed** (earned / purchased / promotional) and under which conditions. The platform can enforce any combination; the choice is not made.
3. **Licensed payout partner**: who pays out, under which contract, with which credentials. None is chosen. Credentials, if ever added, belong in server environment variables, never in the repository.
4. **KYC**: who verifies identity, what is collected, how long it is kept, and how it is protected.
5. **AML / sanctions policy**: thresholds, monitoring, reporting duties, record keeping.
6. **Tax and accounting treatment** of VC sales, rewards, fees and payouts for the company and for the student.
7. **Terms published**: user agreement, withdrawal terms, fee and rate disclosure, refund and dispute rules, in Uzbek (and the other site languages if needed).
8. **Operational runbook**: who approves, who pays, how failures and chargebacks are handled, incident response, staff training, who holds the high-risk permissions.

Further points the owner should decide before any activation (not part of the checklist, because they are policy rather than prerequisites):

- exchange rate and fee level, minimum / maximum / daily / monthly limits, processing time shown to students;
- protection of minors (cash-out for under-age users), and whether purchased VC may ever be refunded in cash;
- data protection: retention of ledger, audit and KYC data against deletion requests (the ledger is immutable by design and uses plain user ids);
- whether VC should expire (the type exists, no job is scheduled);
- reconciliation cadence and who reviews mismatches.

## 3. Switches that stay closed until the questions above are answered

- `COIN_CASHOUT_ALLOWED=false`, `COIN_LIVE_PAYOUT_ALLOWED=false` (server environment, set only on the server by the owner).
- DB flags `cashout_enabled=false`, `cashout_live_payout_enabled=false`.
- `cashout_allow_earned / purchased / promotional = false`.
- All readiness items unconfirmed. No exchange rate set. No payout method offered.

## 4. Before any production release of VIZU Coin (separate from cash-out)

Verified backup with restore check; offline review of migration `b5e1c8a2d7f3`; reward rules, packages and shop products are created **inactive** and activated by staff; decide who gets the
`ECONOMY_*` high-risk permissions (CLI `app.scripts.coin_permissions`, SUPER_ADMIN only); set the setting `purchase_instructions`; confirm the manual-payment procedure with the person who approves purchases.
