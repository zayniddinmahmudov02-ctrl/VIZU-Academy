# VIZU phone verification (Telegram + SMS), mandatory for every account

Status 2026-12-10:

- Part 1 (verification flows, dormant) is **deployed as overlay 99** (migration `c4e8b2a7d915`, no provider settings, banner hidden).
- Part 2 (**mandatory for all users**, migration `d5a1f7c3e9b2`, admin page, new login / registration behaviour) is **deployed as overlay 100 with the
  switch OFF** (`PHONE_VERIFICATION_REQUIRED=false` in the server `.env`, because the code default is ON and no provider credentials exist). Enforcement is not
  active on production. Not pushed; no real SMS or Telegram message sent. Checklist steps 1-4 below are done (backup `pre-phonemand-20261210-162305`). Audit and decisions: `VIZU_ACCOUNT_VERIFICATION_AUDIT.md`.

## The rule

No account of any role (student, teacher, support, content / payment manager, admin, super admin) and no login method (e-mail, phone,
Telegram Mini App) can use the platform until it has a **verified, unique** phone number. Verified accounts are unaffected; their progress,
purchases, wallet, certificates and groups are never touched. Changing the phone number in the profile clears the verification.

Server switch: `PHONE_VERIFICATION_REQUIRED` (env, **default true**). It is deliberately not an admin setting. Set it to `false` for the old
behaviour (rollback = one env value + restart). With the switch on and **no channel configured nobody can verify**: see the checklist.

## Backend enforcement (`services/verification/enforcement.py`, `api/dependencies/auth.py`)

- `get_current_user` (the root of every `require_*` dependency) raises `403 PHONE_VERIFICATION_REQUIRED` for an unverified account. It reads the account on
  every request, so a verified account is released at once and an unverified one is never served by an old token. Response:
  `{"success": false, "message": "PHONE_VERIFICATION_REQUIRED", "code": "PHONE_VERIFICATION_REQUIRED", "action": "VERIFY_PHONE", "verify_url": "/verify-phone"}` + header
  `X-Verification-Required: phone`.
- Exempt (`get_current_user_unverified_ok`): `/auth/phone-verification/*`, `GET /users/me`, `PUT /users/me/language`. Public routes, login, register,
  refresh, logout, the Telegram login and the verification webhook have no user gate. `tests/test_phone_verification_route_enforcement.py` scans every
  route: a new endpoint is gated unless it is on the exempt list.
- Login, refresh and Telegram Mini App login still return tokens (so the user can verify) with `phone_verified` / `phone_verification_required`; the tokens
  only work on the exempt endpoints until the number is verified. `GET /users/me` has `phone_verification_required`.
- Registration: an e-mail account must send `phone_number` (`PHONE_REQUIRED` / `PHONE_INVALID` 422); a phone-login account already has one.
- There are no WebSockets in the app (polling), purpose-scoped media tokens are only issued by gated endpoints.

## Flow

1. The account is sent to `/verify-phone` (own page, outside the dashboard layout; logo, language UZ/DE/EN/RU, logout, persistent notice). Guards
   (`AuthGuard`, `AdminGuard`, `TeacherGuard`, `MeetingGuard`) and the axios 403 handler all end there; no loop (the page has no guard that redirects back).
2. **SMS:** number (country code + number) → `POST …/sms/start` → 6-digit code by SMS → `POST …/verify`. "Change number" restarts with another number.
3. **Telegram:** `POST …/telegram/start` returns `https://t.me/<bot>?start=v_<token>`; the user starts the bot and shares their own contact; the webhook
   verifies; the page polls `GET …/status`.
4. Success sets `users.phone_verified_number / phone_verified_at / phone_verification_method` (`sms`, `telegram`, `admin_override`), then the page
   continues to the wanted page (`?next=`) or the role home. A Super Admin is signed out and signs in again (admin-password step comes next).
5. Both channels unavailable: clear message + support info; nothing pretends to work. One channel: the page says the other is unavailable.

## Security controls

- OTP: 6 digits (`secrets`), expiry 5 min (admin 120–900 s), max 5 wrong attempts (3–10), one-time, resend cooldown 60 s (30–600), max 3 SMS / hour / phone (1–5),
  5 starts / hour / account (1–20), 10 / hour / IP (1–50). All limits are DB-backed (`auth_rate_limit_events`) and editable by the Super Admin within those ranges.
- Storage: only `HMAC-SHA256(SECRET_KEY, challenge|phone|code)` / token hash; `hmac.compare_digest`; never logged, returned or stored in clear. Advisory locks +
  `FOR UPDATE` against concurrent verify / replay. Start responses never reveal whether a number is taken (the claim is refused when the code is entered).
- Telegram contact is accepted only if: private chat, `contact.user_id == from.id`, challenge bound to that Telegram account, unexpired, unused, number equals the
  typed number. The webhook answers 404 without `TELEGRAM_WEBHOOK_SECRET` and 403 on a wrong secret header. The code never registers or replaces a webhook.
- A number is verified on one account only (`uq_users_phone_verified_number`).
- Manual override (Super Admin only): reason ≥ 10 characters, written in one transaction to the append-only `phone_verification_overrides` table (DB trigger
  forbids UPDATE / DELETE) and the audit log. Never silent.
- Logs and admin screens: masked numbers only; never codes, tokens or credentials.
- Retention (`services/verification/retention.py`, hourly job inside the existing scheduler, advisory lock): `code_hash` / `token_hash` of a challenge that is no
  longer pending, or expired > 24 h ago, are set to NULL; challenge rows older than `PHONE_VERIFICATION_RETENTION_DAYS` (default 365, 0 = keep) are deleted.
  The verified number on the account and `phone_verification_overrides` (append-only, no FK) are never touched; challenges of a deleted user cascade.
- Public page `/privacy` (uz / de / en / ru, no login) states purpose, flow, processors (Eskiz, Telegram, hosting), stored data, retention and rights; it is linked
  from `/verify-phone` and the registration phone field. It covers the phone number only, not the whole policy; owner / counsel review pending.

## Admin → Authentication → Verifizierung (`/admin/authentication/verification`)

Statistics (accounts, unverified, without phone, per method, failures, rate-limit hits), enforcement state and a lock-out warning (switch on but no channel),
provider status with an on-demand read-only health check (SMS login / balance, Telegram `getMe` + `getWebhookInfo`; sends nothing, changes no webhook), SMS
delivery-status refresh, channel switches and all limits, verified / unverified / no-phone account list with search and manual override, challenge history
(problems filter, delivery status), immutable override history, audit log. Endpoints: `/api/v1/admin/phone-verification/{overview,settings,users,challenges,audit,overrides,health,delivery/refresh,users/{id}/override}`
(overview: admin panel access; everything else: Super Admin).

## Configuration (names only, values in the server `.env`)

```
PHONE_VERIFICATION_REQUIRED=true            # server switch (default true)
SMS_PROVIDER=eskiz                          # "mock" only for tests / local, refused when APP_ENV=production
SMS_API_LOGIN=<provider login>
SMS_API_SECRET=<provider password / secret>
SMS_SENDER_ID=<approved sender>
SMS_BASE_URL=                               # optional
SMS_OTP_TEMPLATE=<approved text with {code}>
TELEGRAM_BOT_USERNAME=<verification bot, no @>
TELEGRAM_VERIFICATION_BOT_TOKEN=<dedicated bot token>   # else TELEGRAM_BOT_TOKEN is used: never nano_bot / telegram-cours2026
TELEGRAM_WEBHOOK_SECRET=<random secret, header value>
PHONE_VERIFICATION_RETENTION_DAYS=365        # optional, 0 = keep challenge rows
```

Do NOT put the verification bot token into `TELEGRAM_BOT_TOKEN` (that one is the Mini App login bot).

## Production activation checklist (nothing of this has been done)

Missing before go-live (owner): an SMS provider account with approved sender + message template and credentials; a dedicated Telegram bot (token, username)
whose webhook nobody else owns; the webhook secret; a decision on the switch default. **The Eskiz adapter matches the official Eskiz API collection
(checked 2026-12-11: login, send, status_by_id, get-limit; 30-day token) but was never run against the real service**; error bodies (balance, sender, template) are
undocumented, so the first authorised live test decides. A not yet activated Eskiz account can send only its fixed test texts, not our OTP template.
Shared numbers: `python -m app.scripts.phone_verification_audit duplicates` (masked, read-only) for the ownership decision.

1. Owner approves activation (explicitly; this feature locks every unverified account out, including admins).
2. Read-only audit on the server: `python -m app.scripts.phone_verification_audit plan` (counts only; accounts without a number, invalid numbers, shared numbers).
3. Verified backup + restore check (skill `vizu-deploy`); offline SQL review: `alembic upgrade c4e8b2a7d915:d5a1f7c3e9b2 --sql` (adds two nullable columns +
   one table + trigger; downgrade removes exactly these).
4. Deploy with **`PHONE_VERIFICATION_REQUIRED=false`** first (code + migration live, behaviour unchanged), restart, health.
5. Set the provider credentials, bot token / username / webhook secret; restart. Register the webhook **manually** (`setWebhook`,
   `url=https://<site>/api/v1/telegram/verification-webhook`, `secret_token=<TELEGRAM_WEBHOOK_SECRET>`), never for a bot another process uses.
6. Admin page: "Anbieter jetzt prüfen" must show SMS + Telegram healthy; channels enabled; limits reviewed.
7. One authorised live test per channel with the owner's own number / account (real SMS credit, real Telegram message): login → `/verify-phone` → code → access.
8. Prepare support (the page tells users to contact VIZU support) and announce the change to learners.
9. Set `PHONE_VERIFICATION_REQUIRED=true`, restart, smoke: unverified login lands on `/verify-phone`, verified login works, `/admin/authentication/verification`
   shows no lock-out warning, logs clean. Watch the admin counters and failed challenges the first hours.
10. Rollback: `PHONE_VERIFICATION_REQUIRED=false` + restart (data stays); never an automatic migration downgrade.

## Tests (all local)

Backend: `tests/test_phone_verification_{unit,flow,api,migration,enforcement,route_enforcement,hardening_migration}.py` (conftest forces the switch off globally;
`tests/phone_enforcement.py` switches it on). Frontend: `tests/unit/phone-verification-enforcement.test.mjs`, `verification-utils.test.mjs`. E2E:
`e2e/tests/phone-verification-mandatory.spec.ts` (18 scenarios × desktop + Pixel 7; needs the enforced local stack described in its header and
`e2e/tests/support/pv_db.py`). Older E2E specs create accounts without a phone: run them against a backend with `PHONE_VERIFICATION_REQUIRED=false`.
Results of the last run: see `docs/AI_WORK_STATE.md`.

## Known limits

- Real SMS delivery, the Eskiz adapter and the Telegram bot were never exercised against the real services.
- Delivery failure / provider outage are covered by backend tests with the mock provider (modes ok / fail / timeout / auth); the E2E covers "both channels off".
- Accounts whose number is shared by another unverified account: only one can verify it; the other needs a different number or an admin override.
- A phone-login account can only verify the number it logs in with (changing the login number is not part of this feature).
