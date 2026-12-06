# AI work state (handoff)

Updated 2026-12-06. Overwrite at the end of each substantial task (<= 40 lines). Details live in the linked docs, not here.

## Current task

**Medal -> free Mock Modelltest rewards: BUILT AND TESTED LOCALLY, NOT pushed, NOT deployed** (owner restriction: no push / deploy / production migration / restart /
production grants until the owner explicitly authorizes). Everything before it (overlays 52-57) is deployed. Main doc: `docs/MEDAL_MOCK_REWARDS.md`; module-registry §27.

- Finished course (all published lessons) + level medal -> free entitlement, no payment. A1 -> Goethe A1 tests, B1 / B2 / C1 -> Multilevel tests, A2 stored only (no A2 tests).
- Migration `e1f6b3a9c8d4` (3 tables, 5 seeded INACTIVE medals `level-a1..c1`, 5 DISABLED rules) applied to the local DBs only. Production head is still `d7a3c5e9b1f2`.
- Student card on `/achievements` + badge on the exam cards; Super Admin panel on `/admin/achievements` (rules, grant / revoke with reason, history, backfill dry run).
- Deploy checklist (only after the owner says so): backup + restore check, migration SQL preview, restart + health, frontend slot deploy, smoke. Then the Super Admin
  decides medals (seeded vs existing production medals — production medals were NOT inspected), enables rules, runs backfill plan -> review -> apply.

## Waiting for the owner

1. Approve deployment of the reward feature (or changes), and decide: seeded medals vs existing ones, which rules to enable, whether to run the backfill.
2. Push the local tree from GitHub Desktop (overlays 55-57 + this feature are not in origin yet).
3. Known open items: known-issues #43 / #44 / #33 / #39 / #42, stale E2E specs `multilevel-premium` + `multilevel-open-tests` (expect Modelltest 1 locked, but it is free for the first attempt since 2026-12-01).

## Last test results (2026-12-06, local)

Backend full run 1591 passed, 18 skipped, 3 failed (the known #33); `test_mock_rewards` 23 + migration tests green; tsc + eslint clean on changed files; unit 149 / 149;
E2E `mock-rewards.spec.ts` 8 passed (desktop + Pixel 7); related E2E `goethe-a1`, `student-panel`, `dashboard-nav` green, the 3 stale-spec failures above are unrelated.
Local servers stopped, `tsconfig.json` restored, `.next-e2e` kept for the next local E2E.