# VIZU phone verification (Telegram + SMS)

Status 2026-12-10: implemented, tested with mock SMS and simulated Telegram updates, and **deployed to production as overlay 99 in a dormant state**
(migration applied, no provider settings set, so no channel is available and the dashboard banner stays hidden). Not pushed. No real SMS or
Telegram message has been sent. Audit and decisions: `VIZU_ACCOUNT_VERIFICATION_AUDIT.md`.

## Flow

1. Logged-in user opens `/verify-phone` (a banner on the dashboard links there; nothing is blocked).
2. **SMS:** user types the number → `POST /api/v1/auth/phone-verification/sms/start` → code (6 digits, CSPRNG) sent through the provider →
   `POST …/verify` with the code.
3. **Telegram:** `POST …/telegram/start` returns a one-time deep link `https://t.me/<bot>?start=v_<token>`. The user starts the bot, taps the
   native "share contact" button; the webhook checks the rules below and marks the account verified. The page polls `GET …/status` (3 s).
4. Success sets `users.phone_verified_number / phone_verified_at / phone_verification_method` (`telegram`, `sms`, `admin`).

Other endpoints: `POST …/start` (channel in body), `POST …/resend`, `GET …/status` — all `get_current_user`. Webhook: `POST /api/v1/telegram/verification-webhook`
(public, secret header). Admin (`/api/v1/admin/phone-verification/…`): `GET overview` (admin panel access), `PUT settings`, `GET challenges`, `GET audit`,
`POST users/{id}/override` (super admin only; reason ≥ 10 characters; audited).

## Security controls

- OTP: 6 digits via `secrets`, expiry 5 min (admin 120–900 s), max 5 wrong attempts, one-time use, resend cooldown 60 s (admin 30–600 s),
  max 3 SMS / hour / phone, 5 starts / hour / account, 10 / hour / IP. Starting a new challenge supersedes the old one.
- Storage: only `HMAC-SHA256(SECRET_KEY, challenge_id|phone|code)` and a token hash; compared with `hmac.compare_digest`. The OTP is never logged,
  returned or stored in clear. The SMS text template is configurable (`SMS_OTP_TEMPLATE`, `{code}` is replaced by the code; the template must be approved by the provider).
- Telegram contact accepted only if: private chat, `contact.user_id == message.from.id`, token unused and unexpired, contact number equals the typed
  number, number not verified by another account. The bot answers in Uzbek.
- A number can be verified on one account only (partial unique index `uq_users_phone_verified_number`). Start responses do not reveal whether a
  number is taken. Changing the phone in the profile clears verification.
- Admin screens show masked numbers only; never codes, tokens or credentials.

## Configuration (names only, values live in the server `.env`)

| Setting | Purpose |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | existing; used for Bot API replies |
| `TELEGRAM_BOT_USERNAME` | bot name for the deep link (no `@`) |
| `TELEGRAM_WEBHOOK_SECRET` | secret header value; empty → webhook answers 404 |
| `SMS_PROVIDER` | `eskiz` (real) or `mock` (tests / local only; refused in production) |
| `SMS_API_LOGIN`, `SMS_API_SECRET` | provider credentials |
| `SMS_SENDER_ID`, `SMS_BASE_URL`, `SMS_OTP_TEMPLATE` | sender, optional API base, message text |

A channel is usable when it is enabled in **Admin → Authentication → Verifizierung** (`/admin/authentication/verification`) **and** configured.

## Telegram setup (owner, once, not done)

Use a bot that no other process polls or owns a webhook for (Telegram allows one webhook per bot). Never `nano_bot` or `telegram-cours2026`.
Register the webhook manually: `setWebhook` with `url=https://<site>/api/v1/telegram/verification-webhook` and `secret_token=<TELEGRAM_WEBHOOK_SECRET>`.
Keep the token and the secret out of chat and logs.

## SMS provider

`providers/base.py` defines the interface; `mock.py` records messages in memory; `eskiz.py` logs in, caches the token, sends, and maps failures to
`PROVIDER_TIMEOUT / AUTH / REJECTED / ERROR`. **The Eskiz adapter was written from the public API shape and has not been run against the real
service**; Eskiz also requires an approved message template and sender. PlayMobile is not implemented (add a class in `providers/`).

## Database

Migration `c4e8b2a7d915` (additive): table `phone_verification_challenges`, three nullable columns on `users`, unique partial index. Downgrade drops
exactly these. Review the offline SQL (`alembic upgrade a6c3e9f2b8d1:c4e8b2a7d915 --sql`) before production.

## Tests (all local, no network)

`tests/test_phone_verification_unit.py` (helpers, hashing, mock / Eskiz error mapping), `…_flow.py` (SMS, Telegram, limits, duplicates,
concurrency, expiry, account integration, admin), `…_api.py` (401 / 403, webhook secret, HTTP flows, registration + login unchanged),
`…_migration.py`; frontend `tests/unit/verification-utils.test.mjs`. Full backend run 2026-12-10: 2050 passed, 3 known failures (known-issues #33).

## Before production

1. Owner decisions: provider account (Eskiz) + approved template, which bot, whether channels start disabled.
2. Set the settings above on the server, register the webhook, deploy via the normal procedure (backup, migration SQL review).
3. One authorised live test per channel (real SMS credit / real Telegram account) and check the admin overview counters.
4. Decide where `ensure_verified_for` is wired (payments, wallet, recovery) and add the privacy-policy text about phone processing.
