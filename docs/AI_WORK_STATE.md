# AI work state (handoff)

Updated 2026-11-29. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None in progress.

## Last completed (local only, NOT deployed or pushed — owner instruction)

- **Online Kurslar** (`module-registry.md` §13d), migration `e1a7c4b9f2d6` (head). Built on `teacher_courses` + VIZU Pay; no new payment provider.
- Before it: course enrollment + payment states, video invitation links, Uzbek-only sign-in (`d8f3a2b6c4e1`); Claude Code token setup.

## Waiting for the owner

1. Deploy of everything since overlay 33 (backup + migration preview + usual overlay steps). nginx must allow course files up to 50 MB.
2. Payment: still the manual card transfer. An automated provider needs merchant credentials + `gateways.PaymentGateway.parse_webhook`.
3. Card display: only the Online Kurslar checkout masks the receiving card; other VIZU Pay checkouts show it as before — mask them too?
4. After deploy: link the existing banners to courses in Admin → Online Kurslar.
5. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` — known-issues #39. Fresh backup before apply.
6. Push the local tree to GitHub `main` + add secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`).
7. 3 Schreiben sections wait for the Super Admin; the full official Schreiben table if the owner has it.

## Notes

- Production is at overlay 33 (`c7f4a1e9d3b2`).
- Local leftovers (gitignored): `frontend/.next-e2e/`, `backend/uploads/`, test files in `backend/app/protected_storage/`.

## Last test results (2026-11-29)

Backend 1397 passed / 18 skipped / 1 known failure (#33); frontend unit 120 passed, tsc clean, eslint on changed folders clean;
production build OK. E2E: `online-courses` 5/5; teacher marketplace, enrollment-invites, dashboard layout / nav pass (marketplace needs a fresh
`tm_e2e_seed.py` run before it; registration tests hit the local rate limit when repeated). `battle-dashboard` profile-photo test fails on the
long-lived e2e database (leaderboard data; Battle code unchanged).
