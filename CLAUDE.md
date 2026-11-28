# VIZU-DEUTSCH (VIZU Academy)

German-learning platform for Uzbek learners: A1–C1 course LMS, VIZU-Multilevel level test, Vorbereitung mock exams,
VIZU Pay, groups/classroom, Global Chat. Site <https://vizu-deutsch.com>. Users and docs mostly Uzbek; admin UI German.
Active production project: preserve existing behaviour, minimal diffs.

## Stack (verified)

- **Backend** `backend/`: FastAPI, SQLAlchemy 2, Alembic (linear, one head), PostgreSQL (psycopg 3), Pydantic v2. Auth: JWT
  (`app/core/security/jwt.py`), roles `UserRole` (`roles.py`), dependencies in `app/api/dependencies/auth.py`. Every router is
  mounted bare and under `/api/v1` (`app/main.py:_ALL_ROUTERS`); rules in `.claude/rules/architecture.md`.
- **Frontend** `frontend/`: Next.js 16.2 (App Router, Turbopack), React 19.2, TanStack Query, zustand, Tailwind 4, axios.
  Read `frontend/AGENTS.md` first: this Next.js has breaking changes.
- **E2E** `e2e/`: Playwright (Chrome, desktop + Pixel 7), local stack only.
- **Mobile** `mobile/`: Capacitor 8 Android shell (`com.vizuacademy.vizudeutsch`, release key in `mobile/keys/`, gitignored,
  second copy `D:\vz_keys`) loading the live site; iOS = PWA. JDK/SDK on `D:\Android`.
- **Brand**: the only logo is the owner's `frontend/public/branding/vizu-logo-original.jpg`; all logos / icons come from
  `frontend/scripts/generate-brand-assets.py` (`fe/constants/brand.ts`, `LogoMark`). Never draw a logo.
- **Production**: `217.76.62.208:/opt/vizu/VIZU-Academy`, systemd `vizu-backend` / `vizu-frontend`, frontend A/B slots.

## Layout

| Path | What |
| --- | --- |
| `backend/app/api/<module>/` · `services/<module>/` · `models/` | thin routers · business logic · SQLAlchemy models |
| `backend/alembic/versions/` · `app/scripts/` · `tests/` | migrations · data scripts (`plan` / `apply --confirm`) · tests |
| `frontend/src/app/` | routes: `(auth)`, `(dashboard)` = student, `admin/`, `teacher/` |
| `frontend/src/features/<module>/` · `components/` | per-feature services / hooks / components · shared UI |
| `docs/ai-context/` | maps for Claude (below) |

## Load context (never a repo scan)

1. This file, then the module entry in `docs/ai-context/module-registry.md` (grep the heading, read that range only).
2. Only the map the task needs (table), then the source files it names. Other modules only on a direct dependency.
3. Source code wins over docs; fix a stale doc in the same task.

| Task | Read |
| --- | --- |
| Continue / what is open now | `docs/AI_WORK_STATE.md`, then `docs/ai-context/known-issues.md` |
| Feature / bug | `module-registry.md` (that module) |
| Endpoint, permission · table, migration | `api-registry.md` · `database-map.md` + `.claude/rules/database.md` |
| Where is a file · how pieces fit | `backend-map.md` / `frontend-map.md` · `architecture-map.md` |
| Deploy, server, rollback | skill `vizu-deploy`, `deployment-map.md`, `current-state.md` (history: `deploy-history.md`, only if needed) |
| What changed lately · mobile app | `recent-changes.md` · `mobile-app-overview.md` |

Skills (only when the task matches): `vizu-lms`, `vizu-admin`, `vizu-media`, `vizu-chat`, `vizu-deploy`.

## Token efficiency

1. Targeted search (exact function / component / endpoint names) inside the named folders; read line ranges, not whole large files.
2. Never read: `node_modules`, `.next*`, `.venv`, `venv`, `__pycache__`, build / `.gradle` outputs, `protected_storage`, `uploads`,
   logs, `mobile/keys`, `.env` (most are blocked in `.claude/settings.json`).
3. Do not re-read a file you already have unless it changed; do not reload the project after compaction.
4. Reuse existing components, services and utilities; no duplicate implementations, no new abstractions, no unrelated refactoring.
5. Show only failures and the final summary of tests and long commands; never print whole source files.
6. No documentation, plans or summaries beyond what the task needs; no repeated explanations.
7. Never trade away security checks, migration review or the tests a change needs.

## Workflow and report

Locate the exact files → inspect the existing implementation → find the root cause → smallest complete change →
targeted tests → check related behaviour → review the diff. Do not stop after planning when implementation was asked.
Tests in this order: targeted tests → related integration tests → `npx tsc --noEmit` / eslint on changed frontend files →
full suite only at milestones → production build (`.next-e2e`) before a release. Never claim a test ran when it did not.
Report: **ROOT CAUSE · CHANGES · FILES · TESTS · REMAINING ISSUES** — short.

## Models and context

- Sonnet (project default, `.claude/settings.local.json`) for normal coding and debugging; `/model haiku` for small mechanical
  tasks; `/model opus` only for hard architecture or debugging. Effort `high` by default; raise it with `/effort` only when needed.
- One task per session: `/clear` between unrelated tasks, `/compact` when continuing a long one, check `/context` / `/usage`.
- Subagents only for large independent work (they cost usage too); never two agents on the same files; read-only reviewers for audits.

## Commands

Tests, the local test DB and its env vars: `.claude/rules/testing.md`. Frontend: `npx tsc --noEmit`, `npx eslint <files>`,
`npm run test:unit`. Never build into `.next-a` / `.next-b` locally: `NEXT_DIST_DIR=.next-e2e`, restore `tsconfig.json` afterwards.

## Production (details: skill `vizu-deploy`)

Deploy only when the task or the owner asks for it; then run the routine steps without asking at each one: verified backup
with restore check, offline migration SQL review, restart + health, frontend only via `frontend/scripts/deploy-frontend.sh`,
smoke tests, logs. Never: reset git history or delete uncommitted work, automatic DB downgrade, reset a database, delete
student data or files without a verified backup, push to `main` without authorization, touch the Telegram bots
(`nano_bot`, `telegram-cours2026`), their code, DBs or services. Security rules: `.claude/rules/security.md` (always loaded).

## Git and local environment

`git` is not available to Claude (GitHub Desktop's bundled `git.exe` is gone since 2026-11-05); the owner commits / pushes
from GitHub Desktop. Temp / caches on D: (`CLAUDE_CODE_TMPDIR`, `TEMP`, `PIP_CACHE_DIR`, `PLAYWRIGHT_BROWSERS_PATH`, npm cache
→ `D:\vz_tmp\…`); large outputs to `D:\vz_tmp\work\`. Repo files use CRLF, some have a UTF-8 BOM: keep each file's style.

## After a substantial task

Update only what changed: the module entry; API / DB map if endpoints / tables changed; one row in `recent-changes.md`
(newest first, ~10 rows, older ones to the archive); after a deploy `current-state.md` (latest overlay / slot / backup;
the previous overlay row goes to `deploy-history.md`); overwrite `docs/AI_WORK_STATE.md` (≤ 40 lines).
