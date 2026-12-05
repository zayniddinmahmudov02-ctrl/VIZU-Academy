# Hilfsfragen / Support removal (2026-12-06)

The student "Hilfe & Support" (support tickets) feature was removed from code, routes and UI. The two database tables and their
rows were **kept** (historical questions, answers). AI Teacher, Ustozga Savol, notifications and the `SUPPORT` role are untouched.

## Findings (inventory before the change)

| Layer | What existed |
| --- | --- |
| Backend | `models/support.py` (`support_tickets`, `support_messages`, sequence `support_ticket_number_seq`), `services/support.py`, `api/support/router.py` (`/support/*` student, `/admin/support/*` staff), imports in `main.py` (`_ALL_ROUTERS`) and `models/__init__.py`, page registry row + table list in `page_management.py`, banner route key `support` in `student_routes.py`, notifications with `link_path` `/support/<id>` and `/admin/support?ticket=<id>` |
| Frontend | pages `(dashboard)/support`, `(dashboard)/support/[ticketId]`, `admin/support`; `features/support/*`, `features/admin/services/support-admin-service.ts`; admin nav entry; `support.*` translation namespace (de/uz in `translations.ts`, en/ru in `extra/part3.ts`); the sidebar "Hilfe benötigt?" card linked to `/support?new=1` |
| Tests | `tests/test_notifications_support.py` (broadcast tests + a support-validation class), E2E expectations in `dashboard-nav.spec.ts`, `teacher-marketplace.spec.ts` |
| Data (production, read-only counts 2026-12-06) | 2 tickets (1 `IN_PROGRESS`, 1 `ANSWERED`), 6 messages, 6 notifications with a `/support` link. Local test DB: 0 / 0 |

## Changes

- Deleted: the backend module, service, router, model, the three pages, the two feature services, the status badge, the old test class.
- `main.py`, `models/__init__.py`, `page_management.py` (`/admin/support` row and the `support` table group), `student_routes.py` (banner key `support`): references removed. A stored banner that used the key falls back to `/dashboard` (documented behaviour of `student_routes.resolve`).
- `next.config.ts` redirects (307): `/support`, `/support/*` → `/ustozga-savol`; `/admin/support` → `/admin`. Stored notification links keep working.
- Sidebar help card ("Savol yozish") **removed** (first redirected to `/ustozga-savol` in overlay 55, removed entirely on the owner's request in overlay 56 together with the `helpCard` translations); Ustozga Savol stays a normal sidebar entry.
- `test_notifications_support.py` → `test_notifications.py` (broadcast / feed tests only; the feed link test uses `/ustozga-savol/1`).
- E2E: no `sidebar-help` element, `/support` redirects to Ustozga Savol.
- Comments / docstrings that named the feature updated. No dangling reference left (search for model, service, router, service file, paths and translation keys: 0 hits).

## Database

**No migration was added and nothing is dropped.** The tables stay in production with their rows; only the ORM model is gone.

- Migration `f4b8d2e6a1c3` (creates notifications, broadcasts **and** the support tables) is untouched; its `downgrade` still drops the tables, as before. Alembic stays linear with one head `c4e8f1a6d2b9`.
- Do not run `alembic revision --autogenerate` blindly: it would now propose dropping `support_tickets` / `support_messages`.
- `pg_dump` backups (taken before every deploy) contain the rows.

### Future production steps (documented, NOT executed; need the owner's decision)

1. Export the history once (read-only), kept in the backup directory, never in the repository:
   `\copy (select t.number, t.subject, t.category, t.status, t.created_at, m.author_role, m.body, m.created_at from support_tickets t join support_messages m on m.ticket_id = t.id order by t.number, m.created_at) to 'support_history.csv' csv header`
2. Keep the tables indefinitely (a few KB), **or** after the owner confirms the export is enough, one migration:
   `DROP TABLE support_messages; DROP TABLE support_tickets; DROP SEQUENCE IF EXISTS support_ticket_number_seq;` (the same statements as the old `downgrade`). Take a verified backup first; never downgrade automatically.
3. Old notification rows (`link_path like '/support%'`) may stay: the redirect handles them. If the owner wants them gone: a `plan` / `apply --confirm` script is needed (never a blind DELETE).

## Tests

`tests/test_notifications.py`, `test_page_management.py`, `test_student_routes.py`, `test_route_protection.py`: pass (32 + subtests). Full results: `docs/SECURITY_AUDIT_REPORT.md` §Test results.

## Rollback

Local copies of every deleted file: `D:\vz_tmp\work\hilfs_backup\` (outside the repository). In production: the frontend slot switch (`active.env.prev`) and the pre-deploy backup.

## Remaining risks

- One student has an open (`IN_PROGRESS`) ticket and one an answered ticket: they can no longer read them in the app. The conversations are in the database; tell the owner (Ustozga Savol is the replacement channel).
- Staff accounts with the `SUPPORT` role lose the ticket page; they keep their other panel access.
