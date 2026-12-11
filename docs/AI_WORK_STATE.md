# AI work state (2026-12-11, overwrite each session)

## 2026-12-11 Goethe A1 new pictures Modelltests 1-10: ALL DEPLOYED (overlays 102 + 103), not pushed
- 240 hand-built flat-vector pictures (10 x [18 Hören Teil 1 option pictures + 6 Sprechen Teil 3 cards]) as 20 full replacement pages `mtNN-h1-page.png` / `mtNN-s3-sheet.png`; MT1 approved by the owner in chat, MT2-10 approved with the publish orders. Gemini key has no image quota -> SVG via `D:\vz_tmp\work\goethe_img\gi_*` (`gi_mtN.py` -> `gi_review.js` per prefix -> `gi_build3.py` -> `gi_pages3.js` (only new tests, keeps old page bytes) -> `gi_finalize.py`).
- Production: overlay 102 (MT1-5, backup `pre-goethe-pics-20261211-041421`, `apply --confirm 67047cc4cacf`) and overlay 103 (MT6-10, backup `pre-goethe-pics2-20261211-072042`, `apply --confirm 02748dcbc512`, slot `.next-a` `c1140b7d-20261211073518`). Each apply changed only the picture URLs; exam-logic fingerprints of all 10 Modelltests identical before / after; re-plan = 20 x skip; originals `gaNN-*.jpg` kept; 0 log errors, bots active.
- Backend restarted 08:12 CET (the overlay 104 restart also reloaded it): the review page shows all 240 pictures.
- Rollback: `cd backend; DEBUG=false .venv/bin/python -m app.scripts.goethe_a1_illustrations rollback-plan` then `rollback --confirm <id>`. Sprechen image also feeds AI evaluation. NEXT (owner): push from GitHub Desktop; optional look at the pictures on `/admin/mock-exams/goethe-a1/illustrations`. Local suite: 7 known failures + `test_coin_rewards` seeded-rules test (not looked at); migration tests need `VIZU_MIGRATION_TEST_DB_URL`.
## 2026-12-11 MANDATORY PHONE VERIFICATION IS ACTIVE on production (overlay 104, not pushed)
- `PHONE_VERIFICATION_REQUIRED=true` since 08:35 CET (running process confirmed; real unverified requests get 403). Telegram `@vizu_verfication_bot` is the only channel (SMS unconfigured, hidden). 614 of 615 accounts are unverified (322 have no phone) and are locked until each verifies; the Super Admin is verified. Backup `pre-phoneactivate-20261211-082732` (+ `ROLLBACK.txt`), slot `.next-b`, no migration (head `d5a1f7c3e9b2`).
- Rollback: `.env` line -> `false` + `systemctl restart vizu-backend`. Details `docs/VIZU_PHONE_VERIFICATION.md`; tooling `D:\vz_tmp\work\pa_*`.
- Watch: admin `/admin/authentication/verification` (counters, failed challenges), support requests. The 2 accounts that shared the Super Admin number must enter their own numbers (one is a phone-login account: allowed since overlay 104). Foreign / forwarded contact rejection is proven by backend tests only (no second Telegram account on production).
- Open: owner pushes the tree; SMS (Play Mobile credentials) stays off by decision; `ensure_verified_for` unused.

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
