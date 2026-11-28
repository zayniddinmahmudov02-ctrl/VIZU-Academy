# AI work state (handoff)

Updated 2026-11-29. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None in progress.

## Last completed (local only, NOT deployed or pushed — owner instruction)

- Course enrollment + payment states (student cancel, messages, admin enrollments, provider-neutral webhooks; no provider configured),
  video lesson invitation links, Uzbek-only sign-in pages. Migration `d8f3a2b6c4e1` (head). Details: `module-registry.md` §1, §11, §14.
- Earlier today: Claude Code token setup (`CLAUDE.md`, `.claude/settings.json`, history split).

## Waiting for the owner

1. Decide on deploying the three features (backup + migration preview + the usual overlay steps) and which payment provider to connect
   (merchant credentials; implement `gateways.PaymentGateway.parse_webhook`).
2. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` — known-issues #39. Fresh backup before apply.
3. Push the local tree to GitHub `main` + add secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`).
4. 3 Schreiben sections wait for the Super Admin; the full official Schreiben table if the owner has it.

## Notes

- Production is at overlay 33 (`c7f4a1e9d3b2`); everything since (docs, Claude config, the three features) is local only.
- Empty `backend/uploads/` may remain from tests (gitignored).

## Last test results (2026-11-29)

Backend 1386 passed / 18 skipped / 1 known failure (#33, local test DB state); frontend unit 120 passed, tsc clean (eslint: 2 old errors
in untouched lines); production build OK (`.next-e2e`); E2E: new spec 4/4, regression 70 + 44 passed (auth, purchase, access expiry,
video rooms, dashboard nav, multilevel, team, marketplace, stats, admin).
