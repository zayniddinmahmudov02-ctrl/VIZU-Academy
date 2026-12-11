# AI work state (2026-12-11, overwrite each session)

## 2026-12-11 Goethe A1 Modelltest illustrations: PILOT built LOCALLY, awaiting admin approval (nothing deployed, production untouched)
- Audit (read-only on production): 10 published Modelltests, 20 picture pages (10 Hören Teil 1 = 180 option pictures, 10 Sprechen Teil 3 = 60 cards with ?/! marks), all identical to `backend/app/data/goethe_a1/images`; fingerprint of the exam logic per test in `D:\vz_tmp\work\goethe_img\gi_audit.json`. Gemini key has NO image quota (all 6 image models 429) -> the 5 pilot pictures (MT1 Hören Teil 1: Aufgabe 1 a-c, Aufgabe 2 a + c) are hand-built SVG (`gi_svg.py`); Aufgabe 2 b (Kochtopf) is a placeholder in the preview page.
- Assets: `data/goethe_a1/images_v2/` (`mapping.json`, `inventory.json`, `svg/`, `png/`, `pilot/`); review page `/admin/mock-exams/goethe-a1/illustrations` (approve / reject only stored, no publish step yet). Local E2E: full Goethe flow passes with the pilot picture swapped in, fingerprints identical before / during / after, desktop + Pixel 7 OK.
- NEXT: owner approves / rejects the 5 pictures; then redraw the rest per Teil (all 18 / 6 pictures + composite), build the publish script (plan / apply --confirm, backup, only fully approved Teile) and deploy only on request. Tooling `D:\vz_tmp\work\goethe_img\gi_*`.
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
