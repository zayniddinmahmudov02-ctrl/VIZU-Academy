"""Phone-number verification (Telegram contact share or SMS code). Docs: docs/VIZU_PHONE_VERIFICATION.md.

* `phone`     E.164 normalisation and masking (reuses services/auth/identifier.normalize_phone).
* `otp`       6-digit code + HMAC hashes (codes and deep-link tokens are never stored or logged).
* `settings`  admin-editable switches / timings (app_settings key "phone_verification").
* `rate_limiter` / `challenges`  database-backed limits with advisory locks, one row per attempt.
* `providers` SMS provider interface (mock for tests, Eskiz adapter); `telegram_bot` Telegram Bot API client + update handler.
* `service`   the flows used by the routers; `admin`  statistics and the audited override.
"""
