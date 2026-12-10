# AI work state (2026-12-11, overwrite each session)

## 2026-12-11 ACTIVATION of phone verification: prepared, BLOCKED on owner inputs (switch still OFF on production, nothing deployed since overlay 100)
- Checklist DONE: production re-inspected read-only (head `d5a1f7c3e9b2`, backup checksums OK, no SMS / bot / webhook settings set); fresh audit (613 accounts, 0 verified, 322 no phone, 278 phone-login, ONE number shared by the SUPER_ADMIN + 2 students, `phone_verification_audit duplicates` = masked report); Eskiz adapter checked against the official collection + status mapping widened; retention job + `PHONE_VERIFICATION_RETENTION_DAYS` (365); public `/privacy` (uz/de/en/ru) + links; tests: backend full 2080 pass / 7 known failures, unit 199, E2E phone spec 38 (19 x desktop + Pixel 7), tsc + eslint clean. All LOCAL, not deployed (the public privacy text says verification is mandatory: deploy it together with the activation).
- Server helpers (root only, nothing run): `/root/pv_set_secrets.sh` (owner enters Eskiz login / password / sender / approved template, bot username + token on the server; webhook secret generated; `ssh -t root@217.76.62.208 'bash /root/pv_set_secrets.sh'`) and `/root/pv_tool.py` (`cd backend; PYTHONPATH=. .venv/bin/python /root/pv_tool.py check` = readiness, `... webhook` = guarded setWebhook to https://vizu-deutsch.com/api/v1/telegram/verification-webhook). Local copies in `D:\vz_tmp\work\pv_*`.
- NEXT after the owner says "secrets are set": 1 fresh backup + overlay 101 (changed files of this task; tooling pattern `pm_*`), restart when quiet, frontend slot `.next-b`; 2 `pv_tool.py check`; 3 `pv_tool.py webhook`; 4 live SMS + Telegram test with the owner's authorised number / account (an Eskiz account that is not activated can send only its fixed test texts); 5 shared-number decision; 6 switch `true` + restart, confirm the running process reads True; 7 post-activation smoke (unverified blocked, verified fine, bots `nano_bot` / `telegram-cours2026` active).
- Needs the owner: Eskiz account + approved sender + approved OTP template; BotFather bot (`VIZU_Verification_Bot` looked free); one authorised number + Telegram account for the live tests; decision for the shared number (no merge, no auto-verify); OK for the 12-month retention wording on `/privacy`.
## DEPLOYED 2026-12-10 (overlay 100, not pushed) with the switch OFF: MANDATORY phone verification for ALL users
- **Production state:** code + migration `d5a1f7c3e9b2` live, `PHONE_VERIFICATION_REQUIRED=false` in the server `.env` (code default is ON: never remove that line before credentials exist). Backup `pre-phonemand-20261210-162305`, slot `.next-a`. Audit (counts): 606 accounts, all unverified, 322 without a phone, 275 phone-login. No real SMS / Telegram sent.
- **To activate:** provider credentials + dedicated bot + webhook secret, manual `setWebhook`, one authorised live test per channel, then switch true + restart (checklist in `docs/VIZU_PHONE_VERIFICATION.md`, steps 5-10).

- Rule: every role and login method needs a verified unique phone; central 403 `PHONE_VERIFICATION_REQUIRED` in `get_current_user`; exempt only `get_current_user_unverified_ok` endpoints (verification, `GET /users/me`, language). Switch `PHONE_VERIFICATION_REQUIRED` (env, default true). Details, activation checklist, env names: `docs/VIZU_PHONE_VERIFICATION.md`; privacy draft: section 7 of `VIZU_PLAY_PRIVACY_AND_DATA_SAFETY.md`.
- Code: `services/verification/enforcement.py`, `api/dependencies/auth.py`, migration `d5a1f7c3e9b2` (local head; production head `c4e8b2a7d915`), admin API + page `/admin/authentication/verification`, `(verify)/verify-phone` route group, guards + axios 403 handler, register phone field, `app.scripts.phone_verification_audit plan` (read-only counts, never run on production).
- Tests: backend phone set 140 pass; full backend 2074 pass + known failures (`test_a2_audio_manager`, 2x `test_teacher_exams`) + data-accumulation failures of the long-lived `vizu_gcr_test` (4x `test_online_courses`: 713 `teacher_courses` rows vs list cap 300; `test_coin_rewards` / `test_medien_payments` failed once in the first run, pass alone); tsc + eslint on changed files clean (repo-wide eslint errors are in untouched files); unit 199 pass; E2E `phone-verification-mandatory.spec.ts` 18 x desktop + mobile = 36 pass (enforced local stack); legacy auth / admin / enrollment-invites E2E pass with enforcement OFF except the 2 video-room tests (503: no LiveKit locally).
- Older E2E specs create accounts without a phone: run them against a backend with `PHONE_VERIFICATION_REQUIRED=false` (registration of an e-mail account needs a phone otherwise; two specs now fill `register-phone`).
- NOT verified: Eskiz adapter (paths unverified), real SMS / Telegram delivery, webhook registration, delivery-failure UI (backend-tested with the mock provider only).
- Open owner decisions: provider account + approved template + sender, dedicated bot (never `nano_bot` / `telegram-cours2026`), webhook secret, retention wording, activation date. Deploy ONLY with credentials set (default-on switch locks every unverified account out, admins included): follow the 10-step checklist; deploy first with the switch off.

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
