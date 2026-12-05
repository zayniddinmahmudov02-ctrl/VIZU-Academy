# Security audit (2026-12-06)

Scope: the code in the repository (backend, frontend, E2E) plus **read-only** probes of production (public headers, `/docs`, DB
statistics). Nothing on the server was changed. Only findings that were confirmed in code got a fix and a regression test; the rest
is listed as observation or recommendation.

## Summary

| # | Finding | Severity | Status |
| --- | --- | --- | --- |
| 1 | Modelltest texts (Teil description, Lesen text, Schreiben / Sprechen task text) were written by editors as HTML and rendered with `dangerouslySetInnerHTML` for students **without** the sanitizer the project rules require. A content editor (or a stolen editor account) could store `<img onerror=…>` / `<script>`: stored XSS in every student's session (the JWT lives in the browser) | Medium (needs a staff account) | **Fixed** (write and read side) + tests |
| 2 | Refresh tokens were stored in clear text in `refresh_tokens.token`: a database leak = working logins for 30 days | Medium (needs DB read access) | **Fixed**: SHA-256 digest stored; old rows keep working until they rotate; a presented digest never matches a stored digest + tests |
| 3 | `POST /auth/verify-admin-password` (SUPER_ADMIN second step) has no attempt limit | Low (needs a SUPER_ADMIN login) | Recommendation |
| 4 | Telegram `initData` replay window is 24 h (hash verified, `auth_date` checked) | Low | Observation (the Telegram default; keep) |
| 5 | `GET /public/model-tests/{id}/assessment` passes `task.config` through; nothing in the assessment engine stores keys in it today (grading uses options / question fields, which are stripped) | Info | Observation: strip `config` if a task type ever puts keys there |
| 6 | Production `/docs`, `/redoc`, `/openapi.json` are 404 (checked); `APP_ENV=production` is set | OK | — |

## What was checked and found sound

- **Authentication**: login is rate limited per identifier (10 / 15 min) and per IP (50 / 15 min) with keyed hashes, and refuses even a correct password while limited; registration limited per IP; identical 401 message for unknown user and wrong password; banned / suspended / inactive users are re-checked on **every** request (`get_current_user`); logout deletes the whole session (`sid`), password change / reset revokes older tokens (`tokens_valid_after`); refresh tokens rotate (single use) and a short session keeps its absolute expiry; purpose-scoped tokens (video stream, LMS resource, admin preview) are refused as login credentials; Telegram login verifies the HMAC and `auth_date`.
- **Authorization**: all 1 069 routes of `_ALL_ROUTERS` were enumerated; the 40 without a login dependency are the login / register / refresh / logout calls, health, public catalogue reads (courses, modules, languages, books, offers, plans, exam providers / levels), the signed-token file endpoints (video / audio / cover / LMS resource / Medien / battle media) and the two signature-checked webhooks (LiveKit, payment provider: 404 while no provider is configured). Each file endpoint validates its own signed, purpose-scoped, user-scoped token. The existing RBAC / IDOR suites (homework grading, writing / speaking submissions, teacher scope, route protection) pass.
- **Injection**: no `shell=True`, `os.system`, `eval` / `exec`, `pickle` in `app/`; every `subprocess` call uses an argument list with a timeout (ffmpeg / ffprobe); SQL built with f-strings only in operator scripts with constant table names; request data always goes through bound parameters.
- **SSRF / outbound calls**: all outbound HTTP targets are fixed provider URLs or configuration; the Wikimedia importer only accepts `commons.wikimedia.org` / `upload.wikimedia.org`. The Gemini call puts the key in the query string (provider requirement); exceptions are not logged with the URL.
- **Path traversal / uploads**: battle theme assets use a name regex plus `safe_path`; upload rules (extension + MIME + content, size, random names) are covered by `test_upload_path_safety` and the module tests.
- **Mass assignment**: profile update uses an explicit schema; role / ban / active flags only appear in response schemas and admin endpoints guarded by `require_*`.
- **Headers**: `nosniff`, `Referrer-Policy`, HSTS on the site (verified on production); CORS is an allow-list with credentials; no frame-ancestors on purpose (Telegram Mini App, documented in `next.config.ts`).
- **Error handling**: `DEBUG=false` by default, SQL logging only with `DEBUG` in development / test.
- **Database sessions**: file downloads release the pooled connection before streaming (`release_db`, 41 endpoints, known-issues #23).

## Fix details

### 1 Modelltest HTML (stored XSS)

- `app/core/utils/safe_html.py`: `sanitize_rich_html` (same allowlist as the lesson sanitizer plus `div`, `span` and `<img src>` where `src` is `https://…` or a site path; no other attribute; scripts / styles / svg / iframe dropped with their content) and `sanitize_rich_if_html` (text without tags, such as the imported Modelltests with line breaks, is returned unchanged, exactly like the student pages, which show only text that contains tags as HTML).
- `app/schemas/mock_exam/schema.py`: validators on `Teil.description`, `ReadingContent.text`, `WritingTask.task_text`, `SpeakingTask.task_text` (create / update **and** response, because the responses inherit the base) and on `PublicTeilContent.description`.
- `app/services/mock_exam/multilevel_exam_service.py`: the paper payload of the Multilevel exam sanitizes `description`, `text`, both `task_text` on the way out, so rows that were stored before the fix are cleaned on read.
- Tests: `tests/test_safe_html.py` (rich allow / deny cases incl. `javascript:`, `//host`, `data:` image sources, event handlers, svg; plain text untouched; the four schema validators).
- Trade-off: editor markup outside the allowlist (colours, fonts, links) is dropped from exam texts, like in lesson texts.

### 2 Refresh token digest

- `app/repositories/refresh_token/repository.py`: `issue()` stores `sha256:<hex>`; `get_by_token()` matches the digest of the presented token **or** (legacy rows) the raw value, but never a presented value that itself contains `:` (so a leaked digest cannot be replayed as a token). No migration: the column is `String(500)`, the digest is 71 characters. Old rows disappear as sessions rotate or expire (≤ 30 days).
- Tests: `tests/test_refresh_token_hash.py` (3), existing `test_session_revocation.py`, `test_remember_me.py` pass.

## Recommendations (not applied)

1. Rate-limit `verify-admin-password` per user (reuse `services/auth/rate_limit.py`, e.g. 5 failures / 15 min).
2. Add a Content-Security-Policy in report-only mode first (the app uses inline styles / scripts from Next.js; a nonce-based policy needs a build change).
3. Infrastructure (needs SSH / admin approval, **not touched**): confirm the firewall exposes only 80 / 443 / SSH, SSH key-only login, `fail2ban` status, that Postgres listens on localhost only, unattended security updates, backup copy off the server.
4. Optionally store `refresh_tokens` digests with a keyed HMAC (`SECRET_KEY`) instead of plain SHA-256; the tokens have 384 bits of entropy, so plain SHA-256 is already sufficient.
5. Remove the 6 stored notification links to `/support` only with a reviewed script (they redirect now).

## Test results

Local, 2026-12-06, after all changes:

| Check | Result |
| --- | --- |
| Backend full suite (`pytest tests`, 244 s) | **1 505 passed**, 18 skipped, **3 failed**: `test_a2_audio_manager::…readiness_moves_from_configuration_to_ready` and 2 × `test_teacher_exams` — the known baseline (known-issues #33), same three as before this task |
| New / changed tests | `test_safe_html` (+3), `test_refresh_token_hash` (3, new), `test_notifications` (split from `test_notifications_support`) |
| `npx tsc --noEmit` | 0 errors |
| ESLint on the changed frontend files | 0 problems |
| `npm run test:unit` | 141 / 141 passed |
| Production build (`.next-e2e`) | OK, 41 s |
| E2E, 18 specs, desktop + Pixel 7 (222 tests, 9.4 min) | **154 passed, 54 skipped (desktop-only / mobile-only), 3 failed, 11 did not run** (the "did not run" are the tests after a failed serial test) |

E2E failures: (1) `learning-assist` sidebar test counted the new help-card link as a second "Ustozga Savol" entry — **my change; test fixed** (menu entries are counted in `aside nav`, the help card is asserted separately) and re-run green; (2) `multilevel-premium` "all 10 Modelltests locked" still expects the 2026-11-19 rule, but Modelltest 1's first attempt has been free since 2026-12-01 (`vizu_pay/access.py`): stale spec, **not related**; (3) `teacher-marketplace` teacher profile expects 0 students in the shared local E2E database, which already holds 2 enrolments from earlier runs: stateful spec, **not related**. Both (2) and (3) are left as they are and listed under remaining issues.

Not run in this task: the full 49-spec E2E set (Hören / Lesen / Schreiben / Sprechen player flows, AI Teacher with a real key, battle, media) — the backend tests for those modules ran in the full backend suite.
