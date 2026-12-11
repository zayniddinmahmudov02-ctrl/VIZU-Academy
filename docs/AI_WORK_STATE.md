# AI work state (2026-12-11, overwrite each session)

## 2026-12-11 OVERLAY 101 DEPLOYED (not pushed): Play Mobile SMS adapter + callback, retention job, public `/privacy`; Telegram bot still has NO token on the server
- Live: backend restarted 01:09 (quiet), slot `.next-b` (`c1140b7d-20261211011030`), backup `pre-playmobile-20261211-010627` (restore check 240 tables 0 differing), no migration (head `d5a1f7c3e9b2`), `PHONE_VERIFICATION_REQUIRED=false` (running process reads False), nano_bot / telegram-cours2026 active, 0 log errors, `/privacy` 200, callback + webhook 404 (secrets unset). Overlay tooling `D:\vz_tmp\work\pn_*`.
- Telegram bot LIVE-CONFIGURED 2026-12-11 01:4x: owner wrote token + username + webhook secret (backup `env-before-pv-secrets-20261211-012631`); backend restarted 01:44 when quiet; getMe OK (`vizu_verfication_bot`), getWebhookInfo was empty, `pv_tool.py webhook` registered `https://vizu-deutsch.com/api/v1/telegram/verification-webhook` (secret_token, allowed_updates=message); public URL answers 403 without / with a wrong secret, 0 log errors, nano_bot / telegram-cours2026 running since 2026-12-09 untouched. Telegram channel switch is still OFF in app_settings. `/privacy` wording now says verification is NOT yet mandatory (slot `.next-a`, `c1140b7d-20261211014759`).
- NEXT: owner names the test account + own phone number (the shared number needs his decision first) -> `pv_tool.py channel telegram on` -> owner opens `/verify-phone`, chooses Telegram, shares own contact (success) and a foreign contact (must be rejected) -> `pv_tool.py telegram-state` -> `channel telegram off`. Then Play Mobile credentials + one live SMS; switch stays `false` until both pass.
- Play Mobile: set login / password / approved originator / template id via `bash /root/pv_set_secrets.sh sms` (choose playmobile), one authorised number for ONE live OTP, optional callback URL printed by the script. Adapter facts: `POST https://send.smsxabar.uz/broker-api/send`, 200 = accepted not delivered, ambiguous outcomes keep the challenge pending (`delivery_uncertain`), no credential check exists (health = config only), callback secret in the path. Details `docs/VIZU_PHONE_VERIFICATION.md`.
- Switch `true` only after: real SMS + Telegram live tests pass, duplicate ownership decided, admin flows verified, backup + rollback ready; then restart and confirm the running process reads True. The `/privacy` text already says verification is mandatory.
## DEPLOYED 2026-12-10 (overlay 100, not pushed) with the switch OFF: MANDATORY phone verification for ALL users
- **Production state:** code + migration `d5a1f7c3e9b2` live, `PHONE_VERIFICATION_REQUIRED=false` in the server `.env` (code default is ON: never remove that line before credentials exist). Backup `pre-phonemand-20261210-162305`, slot `.next-a`. Audit (counts): 606 accounts, all unverified, 322 without a phone, 275 phone-login. No real SMS / Telegram sent.

- Rule: every role and login method needs a verified unique phone; central 403 `PHONE_VERIFICATION_REQUIRED` in `get_current_user`; exempt only `get_current_user_unverified_ok` endpoints (verification, `GET /users/me`, language). Switch `PHONE_VERIFICATION_REQUIRED` (env, default true). Details, activation checklist, env names: `docs/VIZU_PHONE_VERIFICATION.md`; privacy draft: section 7 of `VIZU_PLAY_PRIVACY_AND_DATA_SAFETY.md`.
- Code: `services/verification/enforcement.py`, `api/dependencies/auth.py`, migration `d5a1f7c3e9b2` (local head; production head `c4e8b2a7d915`), admin API + page `/admin/authentication/verification`, `(verify)/verify-phone` route group, guards + axios 403 handler, register phone field, `app.scripts.phone_verification_audit plan` (read-only counts, never run on production).

## DEPLOYED 2026-12-10 (overlay 99, not pushed): phone verification part 1, Telegram + SMS (dormant) + Play web gate

- Production: migration `c4e8b2a7d915` applied, backend restarted 14:31, slot `.next-b`, backup `pre-phoneverif-20261210-142759`; no provider settings on the server, banner hidden, webhook 404.

## 2026-12-10 Google Play preparation (Capacitor app; APK / AAB local, nothing uploaded / pushed)

- Docs: `docs/VIZU_ANDROID_AUDIT.md`, `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md`, `VIZU_PLAY_PRIVACY_AND_DATA_SAFETY.md`, `VIZU_PLAY_STORE_LISTING.md`, `VIZU_PLAY_STORE_RELEASE_CHECKLIST.md` (start there).
- Open: privacy / terms pages + account deletion (build), payment policy choice P1 / P2, owner signs the AAB, real-device tests, Play account.

## DEPLOYED 2026-12-09 (not pushed): overlays 95-98 (group video-course access, results statistics, fixes)

- Details in `docs/ai-context/recent-changes.md` / `current-state.md`. LESSON: new frontend services must use `/api/v1/...`.

## OPEN: overlay 87 data scripts NOT applied on production (owner must allow)

- `goethe_a1_scale_100` (plan `53a082491f45`) and `vizu_multilevel_level_bands` (plan `491410438abe`): re-plan first, `apply --confirm <id> --backup-dir <dir>`, off-peak. Order in `docs/VIZU_DIALOG.md`.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-99 + the local mandatory-verification work).
2. Dialog: phone check, first students in `/admin/dialog`; Claude Haiku tutor judge key via a secure prompt.
3. Server decisions: SSH keys only, restrict 443 to Cloudflare, non-root service user, reboot. Rotate the Gemini key pasted in chat; revoke the pasted GitHub token.
4. Packages (A1->B1, A1->C1) do not accept shop promo codes; Checkout VC open decisions.
- Known failing local tests: `test_a2_audio_manager` readiness, 2x `test_teacher_exams`, `test_online_courses` on a bloated `vizu_gcr_test`; `battle-dashboard.spec.ts` "profile photo"; `medien-vinyl-player` needs ffmpeg.
