# AI work state (2026-12-07, overwrite each session)

## Done and DEPLOYED (overlay 80, 2026-12-07, owner: "deploy qil to'liq"): Online Kurslar free places

Backup `pre-onlineseats-20261207-084547`, backend restart 08:52 (health 200, 0 tracebacks, no migration), frontend slot `.next-b` (`c1140b7d-20261207085329`), 7 pages 200 on both hosts, bots active. Not pushed to GitHub.

- Free places now come from the Teacher-panel group: `courses.seats_taken` = active `student` members of `course.group_id` + payments waiting for approval; no group yet = enrollments. `seats_left = max_students − taken` (admission number), so add / remove in the Teacher panel changes it and `COURSE_FULL` / catalog hiding follow.
- Student UI: red banner with only the free number (`seats-banner.tsx`) on the catalog card (`online-card-seats`) and at the top of the course page (`online-seats-banner`); "full" text at 0. Module-registry 13d updated.
- Tests: `test_online_courses` + `test_teacher_market` + `test_payment_enrollment` 37 passed (new `test_free_places_come_from_the_classroom_group`); tsc + eslint clean. No E2E run (no local stack up), no unit test change.

## Done earlier: VIZU Coin (VC) is LIVE on production (overlay 79, 2026-12-07)

Details `docs/VIZU_COIN.md`, `docs/VIZU_COIN_COMPLIANCE_READINESS.md`, module-registry 29, `current-state.md` (backup `pre-vizucoin-20261207-042210`). Production alembic head `b5e1c8a2d7f3`. Cash-out is CLOSED (server locks unset, DB flags unset, readiness unconfirmed). 0 VC issued, rules inactive.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`).
2. Staff: create VC packages / shop products and activate reward rules (Admin → VIZU Economy); set `purchase_instructions`.
3. Cash-out: the eight readiness questions are unanswered; keep it closed.
4. Unwired reward events and no automatic payment provider (`docs/VIZU_COIN.md` "Known gaps").
5. Kreuzworträtsel: background music upload, real-device check of sounds.
6. Optional: free places in the dashboard Werbung-Banner (untouched).

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched).

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) is stopped. No `.next-e2e` built this task. Deploy tooling for this overlay: `D:\vz_tmp\work\os_*`.
