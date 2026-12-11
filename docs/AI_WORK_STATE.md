# AI work state (2026-12-11, overwrite each session)

## 2026-12-11 Goethe A2 Vorbereitung: BUILT + tested LOCALLY, NOT deployed, NOT pushed (owner: show it in the test environment first, no production without permission)
- Spec: A2 level in the Vorbereitung hub -> Goethe A2; Modelltest 1 free (first attempt), 2-10 paid 29 000 UZS (or A2 course = owner default, to confirm); Lesen / Hören automatic (1.25 per task), Schreiben + Sprechen by the AI (Super Admin override raw 0-20); 100 points, pass 60 / written 45 / Sprechen 15; Hören audio plays once; no Übung mode. Details `module-registry.md` section 32.
- Local stack (stopped at the end): DB `vizu_gcr_e2e` holds the import (`goethe_a2_import`) + the 10 real MP3s (`goethe_a2_audio --publish`), backend :8000 with `PHONE_VERIFICATION_REQUIRED=false`, `.next-e2e` build. Tests: `test_goethe_a2.py` 11 + `test_goethe_a2_product.py` 7, `e2e/tests/goethe-a2.spec.ts` 4 (desktop + Pixel 7), A1 / Multilevel / wallet / learning-assist specs unchanged (3 known stale failures: multilevel-premium "all 10 locked", AI Teacher x2).
- To go live (only after the owner says so): fresh backup + restore check, overlay (LF), `goethe_a2_import plan/apply`, `goethe_a2_audio plan/apply --dir <MP3 folder> --confirm <id>` (publish after checking), frontend deploy script, smoke. Open owner decisions: A2 course owners get the tests free? certificate / Coin Shop / medal rewards for A2? admin A2 overview page + admin audio page (not built)?
- Findings for the owner: lowercase "x" in JSON (UI shows X), MP3s 14.8-16.8 min vs PDF "ca. 30 Minuten", "20-30" hyphen vs PDF dash, `vizu_logo.png` not used (site logo only), Sprechen is a paired exam, adapted as solo practice; "play once" is enforced by the player + server window, a determined user can still save the stream.
## 2026-12-11 Goethe A1 new pictures Modelltests 1-10: ALL DEPLOYED (overlays 102 + 103), not pushed
- 240 SVG pictures as 20 replacement pages, backups `pre-goethe-pics-20261211-041421` / `pre-goethe-pics2-20261211-072042`; rollback `goethe_a1_illustrations rollback-plan` then `rollback --confirm <id>`; tooling `D:\vz_tmp\work\goethe_img\gi_*`. Details `recent-changes.md`.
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
