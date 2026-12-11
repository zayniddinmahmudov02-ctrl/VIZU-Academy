# AI work state (2026-12-11, overwrite each session)

## 2026-12-11 Goethe A1 new pictures Modelltests 1-10: ALL DEPLOYED (overlays 102 + 103), not pushed
- 240 hand-built flat-vector pictures (10 x [18 Hören Teil 1 option pictures + 6 Sprechen Teil 3 cards]) as 20 full replacement pages `mtNN-h1-page.png` / `mtNN-s3-sheet.png`; MT1 approved by the owner in chat, MT2-10 approved with the publish orders. Gemini key has no image quota -> SVG via `D:\vz_tmp\work\goethe_img\gi_*` (`gi_mtN.py` -> `gi_review.js` per prefix -> `gi_build3.py` -> `gi_pages3.js` (only new tests, keeps old page bytes) -> `gi_finalize.py`).
- Production: overlay 102 (MT1-5, backup `pre-goethe-pics-20261211-041421`, `apply --confirm 67047cc4cacf`) and overlay 103 (MT6-10, backup `pre-goethe-pics2-20261211-072042`, `apply --confirm 02748dcbc512`, slot `.next-a` `c1140b7d-20261211073518`). Each apply changed only the picture URLs; exam-logic fingerprints of all 10 Modelltests identical before / after; re-plan = 20 x skip; originals `gaNN-*.jpg` kept; 0 log errors, bots active.
- Backend restart for overlay 103 was waiting for a quiet moment (exam traffic): the review page caches mapping.json (`lru_cache`) and shows the 120-picture state until the restart; students already see all 20 new pages. Check `journalctl` / `restart-since.txt` in the backup dir.
- Rollback: `cd backend; DEBUG=false .venv/bin/python -m app.scripts.goethe_a1_illustrations rollback-plan` then `rollback --confirm <id>`. Sprechen image also feeds AI evaluation. NEXT (owner): push from GitHub Desktop; optional look at the pictures on `/admin/mock-exams/goethe-a1/illustrations`. Local suite: 7 known failures + `test_coin_rewards` seeded-rules test (not looked at); migration tests need `VIZU_MIGRATION_TEST_DB_URL`.
## 2026-12-11 Phone verification: overlay 101 + Telegram bot LIVE (not pushed), switch `PHONE_VERIFICATION_REQUIRED=false`
- Production: Play Mobile adapter + retention + `/privacy` (not-yet-mandatory wording) deployed, backup `pre-playmobile-20261211-010627`, slot `.next-a` (`c1140b7d-20261211014759`). Telegram `@vizu_verfication_bot`: getMe OK, webhook registered, owner verified the Super Admin account through Telegram (1 challenge, audit ok); foreign-contact rejection NOT proven on production (backend test only); channel switch OFF again; the 2 students sharing the Super Admin number cannot verify it. nano_bot / telegram-cours2026 untouched.
- Open: Play Mobile credentials (`bash /root/pv_set_secrets.sh sms`) + ONE live SMS to an authorised number; switch `true` only after SMS + Telegram tests, admin flows, backup / rollback; then restart and confirm the running process reads True. Details `docs/VIZU_PHONE_VERIFICATION.md`.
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
