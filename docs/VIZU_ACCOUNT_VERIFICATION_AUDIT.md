# VIZU account verification — audit of the existing system (2026-12-10)

Written before the phone verification feature was built. Source code wins over this document.
Status: local only, not deployed, not pushed.

## 1. What existed

| Area | State before the work | Where |
| --- | --- | --- |
| Registration | `POST /auth/register`: email **or** phone as identifier, password, `full_name`. A phone number is stored normalised, **never verified**. | `backend/app/api/auth/router.py`, `services/auth/service.py`, `services/auth/identifier.py` |
| Login | email or phone + password, JWT access + refresh, "remember me", session revocation, login history. Admin panel needs a second factor (`SUPER_ADMIN_VERIFICATION_PASSWORD`). | `services/auth/service.py`, `core/security/jwt.py` |
| Telegram login | Mini-App `initData` signature check (`TELEGRAM_BOT_TOKEN`), no phone check. | `test_telegram_login`, `test_telegram_init_data_validation` |
| Telegram bot / webhook | The backend has **no webhook and no polling** for a bot. Outbound Bot API calls only. The bots `nano_bot` and `telegram-cours2026` are separate, off-limits systems. | — |
| SMS | none (no provider, no code) | — |
| Rate limiting | DB-backed, HMAC-keyed hashes in `auth_rate_limit_events` (login / register / reset). No Redis. | `services/auth/rate_limit.py` |
| Roles / RBAC | `UserRole`; `get_current_user`, `require_admin_panel_access`, `require_super_admin` | `api/dependencies/auth.py` |
| Settings store | `app_settings` (key / JSON) with audit log | `services/…` |
| Audit | `audit_logs` (actor, action, details) | `models/audit_log.py` |

Gaps: nothing proves that a stored phone number belongs to its user; the same number can sit on several accounts; there is no admin view of
verification and no hook for "protected actions".

## 2. Decisions

- **No second user / auth system.** Verification is a state on `users` (`phone_verified_number`, `phone_verified_at`, `phone_verification_method`)
  plus one challenge table. Login and registration are unchanged; existing users stay **unverified** (no automatic verification).
- **One verified owner per number**, enforced by a partial unique index (race-safe), not only by a check.
- **Reuse** `app_settings`, `audit_logs`, `auth_rate_limit_events` (new actions `pv_start` / `pv_limited`), `get_current_user`, the JWT session,
  the `requests` library for outbound calls, `SECRET_KEY` as HMAC key.
- **Telegram:** the backend only *receives* updates on one new public webhook route guarded by a secret header. It never registers a webhook
  itself (see `VIZU_PHONE_VERIFICATION.md`, "Telegram setup").
- **SMS:** provider interface + mock + Eskiz adapter; the mock is refused when `APP_ENV=production`.
- **Additive migration only** (`c4e8b2a7d915`, down-revision `a6c3e9f2b8d1`).

## 3. Risks found and handled

| Risk | Handling |
| --- | --- |
| Phone enumeration through "number already used" | `start` answers the same way for free and taken numbers; the conflict only appears when a code is verified / the contact is shared, and only to the logged-in owner of the challenge. |
| OTP brute force | 5 wrong attempts kill the code; per-user advisory lock; constant-time compare. |
| SMS pumping / cost abuse | 3 SMS / hour / phone, 5 starts / hour / account, 10 / hour / IP, resend cooldown (default 60 s, admin range 30–600). |
| Stolen contact / wrong person in Telegram | contact accepted only if `contact.user_id == message.from.id`, private chat, one-time token, number equals the typed number. |
| Webhook spoofing | `X-Telegram-Bot-Api-Secret-Token` compared in constant time; no secret configured → 404. |
| Secrets in logs / responses | OTP and tokens only as HMAC hashes; provider errors mapped to codes; masked numbers (`+998*******67`) in admin and audit. |
| Account takeover by changing the phone | a profile phone change clears the verification (`reset_if_phone_changed`). |

## 4. Not covered / out of scope

- `ensure_verified_for(db, user, action)` exists and the admin can mark actions as required, but **no existing flow calls it yet** (payments,
  wallet, recovery are untouched on purpose).
- Account recovery through the verified phone is not built.
- No real SMS or Telegram delivery was tested (no credentials, no approval).
