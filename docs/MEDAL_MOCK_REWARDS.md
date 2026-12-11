# Medal → free Mock Modelltest rewards ("Free Course Completion Reward")

Status 2026-12-06: **DEPLOYED (overlay 58, owner approval)**; first built and tested locally — migration `e1f6b3a9c8d4` applied on production, backend + frontend live,
the five seeded medals are inactive, all rules disabled, 0 entitlements, nothing granted. Activation is an explicit Super Admin action (Admin → Achievements → Mock-Belohnungen: activate the medal, enable the rule, review the backfill plan).

## 1. Business rules

- A student who **really completes a course level** (A1–C1) **and owns the matching level medal** receives a free, level-specific reward:
  access to the Mock Modelltests of the rule's product. Entitlements accumulate (A1 + B1 stay active together).
- It is **no payment**: no order, price, receipt or promo code is created; VIZU Pay history and paid access are never touched.
- Permanent by default; a rule may set `valid_days` (expiry). Expired rows stop giving access but stay in the history.
- One row per (student, level) — `uq_mock_reward_user_level` + `INSERT … ON CONFLICT DO NOTHING`; issuing is automatic and idempotent.
- Course completed = **every published lesson of the level is completed** (`achievements.level_course_completed`, same data the lesson
  progress uses). Medal holders whose course data is incomplete get nothing (server re-checks; the client decides nothing).
- A **revoked** reward is never re-granted automatically; only a Super Admin can re-activate it (manual grant).
- Rules are **seeded disabled**. Enabling a rule records `enabled_at`: students who finished before that moment only get the reward through the
  reviewed backfill — unless the rule's `grant_existing` flag is on.

## 2. Medal → test mapping (owner decision 2026-12-06: "map to existing products")

| Level | Medal key | Opens | Notes |
| --- | --- | --- | --- |
| A1 | `level-a1` | Goethe A1 Modelltests (provider GOETHE, level A1, up to 10) | A1 course owners already get these free (`owns_level(user,"A1")`) — the reward matters for students who completed the A1 course by other means (group, promo, expired access) |
| A2 | `level-a2` | Goethe A2 Modelltests (`GOETHE_A2`, migration `e8c4a1f7b3d6`, 2026-12-11; before: `product` NULL) | opens only the A2 tests (all 10, free); the rule stays disabled and the medal inactive until a Super Admin enables them |
| B1 / B2 / C1 | `level-b1`, `level-b2`, `level-c1` | VIZU Multilevel B1–C1 Modelltests (level title "Multilevel B1–C1") | each level reward opens the **same** Multilevel set (there are no separate B1 / B2 / C1 tests) |

The admin can change medal and product per level (Admin → Achievements / Medals → "Mock-Belohnungen"). The product is snapshotted on the
entitlement at grant time.

## 3. Lifecycle

1. Lesson completion (`lms/progress.py`) or `GET /achievements/me` runs `achievements.evaluate_user`.
2. The new condition `LEVEL_COURSE_COMPLETED` (params: `level`) awards the level medal (`award()` is idempotent).
3. A newly inserted medal calls `mock_rewards.grant_for_medal`; `evaluate_user` also ends with `reconcile_user` (catches a missed grant).
4. `grant_if_eligible` re-verifies: rule enabled, medal owned, course really completed, not completed before `enabled_at` (unless
   `grant_existing`), no existing row → inserts the entitlement (`source` AUTO), writes an event and an in-app notification (type `achievement`,
   link `/achievements`).
5. Access: `vizu_pay/access.py:can_access_model_test` has one extra `or has_mock_reward_access(...)` in the Goethe A1 and the Multilevel branch.
   The reward counts only while the row is ACTIVE, not expired, the product matches and the medal is still owned (manual grants without a
   medal have `achievement_id` NULL and need no medal).
6. Revoke (Super Admin, reason ≥ 5 chars) → status REVOKED, access gone immediately (session cache cleared), history + audit entry.

## 4. Admin management (Super Admin only)

Admin → Achievements / Medals → section "Mock-Belohnungen (Kursabschluss)":
rules table (enable, medal, product, validity days, grant-existing), manual grant (student UUID, level, mandatory reason, optional days),
entitlement list with search (name / e-mail), level + status filter, per-student view (medals, unlocked levels, rewards, events), history
per entitlement, revoke with reason, backfill dry run + apply. The medal form supports the condition "Kurs abgeschlossen" (`LEVEL_COURSE_COMPLETED`).

## 5. Security

- All admin endpoints: `require_super_admin`; the student endpoint `GET /achievements/mock-rewards` uses `get_current_user` and takes **no user
  parameter** (own rows only → no IDOR). Request bodies use `extra="forbid"`; errors are `HTTPException("CODE: text")`.
- No frontend-only bypass: the cards, badge and "Jetzt testen" link only display server data; every test start goes through
  `can_access_model_test`.
- Wrong level stays locked (A1 reward never opens Multilevel; B1 never opens Goethe A1); other students are unaffected.
- Every grant / revoke / rule change / backfill writes `MockRewardEvent` + `audit_logs` (`mock_reward_manual_grant`, `mock_reward_revoked`,
  `mock_reward_rule_updated`, `mock_reward_backfill_applied`).
- Student search treats `%` and `_` literally (escaped LIKE).

## 6. Backfill (students who finished before the feature)

`python -m app.scripts.mock_rewards_backfill plan` (read-only) lists, per enabled rule, medal holders without a reward row whose course is
really completed and prints a plan id (sha1 of the eligible pairs). `apply --confirm <plan id> --reason "…" [--actor-email …]` applies exactly
that plan (id recomputed; a changed population → `PLAN_CHANGED`), idempotent, source BACKFILL, audited. The same two steps exist in the admin
UI (Probelauf / Plan ausführen). **Never run automatically on production** — only after the owner approves, with a backup first.

## 7. Endpoints (mounted bare and under `/api/v1`)

| Method + path | Auth |
| --- | --- |
| `GET /achievements/mock-rewards` | `get_current_user` (own rows) |
| `GET /admin/achievements/mock-rewards/rules` | Super Admin |
| `PUT /admin/achievements/mock-rewards/rules/{level}` | Super Admin |
| `GET /admin/achievements/mock-rewards/entitlements?q&level&status&page&size` | Super Admin |
| `GET /admin/achievements/mock-rewards/users/{user_id}` | Super Admin |
| `POST /admin/achievements/mock-rewards/grant` (`user_id, course_level, reason, expires_in_days?`) | Super Admin |
| `POST /admin/achievements/mock-rewards/entitlements/{id}/revoke` (`reason`) | Super Admin |
| `GET /admin/achievements/mock-rewards/entitlements/{id}/history` | Super Admin |
| `GET /admin/achievements/mock-rewards/backfill/plan` · `POST …/backfill/apply` (`plan_id, reason`) | Super Admin |

The student Multilevel / Goethe A1 exam lists (`GET /multilevel-exam/exams`, `GET /goethe-a1/exams`) gained `reward_unlocked`.

## 8. Database (migration `e1f6b3a9c8d4_mock_rewards`, revises `d7a3c5e9b1f2`, additive)

- `mock_reward_rules` — one row per level: `course_level` (unique), `achievement_id` (FK SET NULL), `product`, `is_enabled`, `grant_existing`,
  `enabled_at`, `valid_days`, `updated_by_id`.
- `mock_reward_entitlements` — `user_id` (CASCADE), `achievement_id` (SET NULL), `course_level`, `reward_type`, `product`, `status`
  (ACTIVE | REVOKED), `source` (AUTO | BACKFILL | ADMIN), `granted_at`, `expires_at`, `granted_by_id`, `revoked_at`, `revoked_by_id`,
  `revocation_reason`, `details` (JSONB); unique `uq_mock_reward_user_level`, index `ix_mock_reward_ent_product_status`.
- `mock_reward_events` — append-only history (`entitlement_id`, `user_id`, `action`, `source`, `actor_id`, `reason`).
- Seed: five **inactive** medals `level-a1 … level-c1` (condition `LEVEL_COURSE_COMPLETED`, reward NONE, category `level_medals`) and five
  **disabled** rules. Downgrade drops the tables and deletes seeded medals only when nobody earned them.
- **Production medals are not known** (the read-only production check was not run: this task is local-only). Before activation the owner
  decides whether the seeded medals are used or the rules point to existing medals; activation = set medal active + enable the rule.

## 9. Tests

Backend `tests/test_mock_rewards.py` (23: routes 401/403, per level, incomplete course, missing medal, duplicates, wrong-level denied, paid
access intact, revoked denied, expiry, backfill plan/apply, admin list/search/user view) and `tests/test_mock_rewards_migration.py`
(up → down → up, earned medal survives downgrade). E2E `e2e/tests/mock-rewards.spec.ts` (local stack, desktop + Pixel 7).
