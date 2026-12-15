# AI work state (2026-12-16, overwrite each session)

## 2026-12-16 PWA failed-fetch incident: DEPLOYED
- Root browser defect: `public/sw.js` cacheFirst fetch at line 162 had no catch, and ordinary API GET responses used a runtime cache/network fallback.
- Fix: cache-static-only behavior; every API request bypasses Cache Storage; cache-miss fetch catches network failure; old caches are deleted; `/sw.js` is no-store.
- Production: both frontend overlay backups created, active slot `.next-a`, backend/frontend/nginx/PostgreSQL active, public pages and health 200, anonymous Group API 401, CORS preflight 200.
- Validation: TypeScript, changed-file ESLint, node SW syntax, 199 frontend unit tests, final production build, 12 Study Groups tests + 36 subtests. Real authenticated login not run with production credentials.
## 2026-12-12 Phone verification made OPTIONAL: DEPLOYED as overlay 107 (owner said "deploy qil" after the first SSH attempt was denied), not pushed
- Production: backup `pre-phoneopt-20261212-195441` (restore check ok, `env.before-optional`, `ROLLBACK.txt`), 8 files, `.env` switch `false` + backend restart 19:57 (0 log errors, 213 x 200, 0 real 403), frontend slot `.next-a` (`c1140b7d-20261212195829`), 20 URLs 200, skip button + Settings card in the build. Back to mandatory = `.env` line `true` + restart. NOT verified on production: a real unverified user clicking skip / Settings (no test users allowed).
- (history of the local work:)
- Owner: no mandatory Telegram verification; a skip button; verification moves to Settings. Done: config default false, skip button on `/verify-phone`, new registrations see that page once, register phone optional, Settings card, wording in uz/de/en/ru + `/privacy`. Docs `docs/VIZU_PHONE_VERIFICATION.md` (top), `module-registry.md` section 5.
- Tests: backend 68 passed (enforcement / flow / auth), tsc + eslint ok, Playwright `phone-verification-optional` + `auth` 40 passed / 2 skipped; `enrollment-invites` failed at the invite creation (503, no local LiveKit) before reaching my change; the enforced spec `phone-verification-mandatory` was NOT re-run.
- Tooling `D:\vz_tmp\work\pvo_*` (files, gen_pre, pull, stage, 10_install, 20_switch, 30_front, logs `pvo_*.log`).
## 2026-12-11 Goethe A2 certificate + Coin Shop + medal reward: DEPLOYED as overlay 106 (owner: "A2 sertifikat, Coin Shop va medal mukofotlarini ham qo'sh"), NOT pushed
- Certificate only for a PASSED A2 exam (no per-part pass mark; all four parts listed), number `VIZU-GA2-<year>-<10 hex>`, registry id `ga2:<attempt>`, result-page card, admin Zertifikate, Ma'lumot stats. Coin Shop item `product:goethe_a2` (29 000 UZS, VC part payment, Aktiv / Olingan). Medal reward product `GOETHE_A2` (migration `e8c4a1f7b3d6`, CHECK constraints widened, A2 rule mapped).
- Production: 19 files, backup `pre-goethe-a2x-20261211-142020` (restore check ok, `overlay-originals.tar`, `migration-e8c4a1f7b3d6.sql`), migration 14:23, backend restart 14:24, frontend slot `.next-b` (`c1140b7d-20261211142443`), 0 log errors. Tooling `D:\vz_tmp\work\a2x_*`. Local: full backend suite 8 known failures only, `goethe-a2.spec.ts` 4 passed, mock-rewards / wallet-economy / goethe-a1 specs 30 passed.
- OWNER ACTION: the A2 reward rule stays DISABLED and medal `level-a2` inactive (nothing granted). Switch both on in Admin -> Achievements when wanted. NOT verified on production: a real passed attempt + certificate download, a real medal grant. Rollback: frontend `active.env.prev` + restart; files from `overlay-originals.tar`; migration downgrade only on request.
## 2026-12-11 Goethe A2 Vorbereitung: DEPLOYED to production as overlay 105 (owner: "to'liq deploy qil A1 kabi tizimda"), NOT pushed
- Spec: A2 level in the Vorbereitung hub -> Goethe A2; Modelltest 1 free (first attempt), 2-10 paid 29 000 UZS (or A2 course = owner default, to confirm); Lesen / Hören automatic (1.25 per task), Schreiben + Sprechen by the AI (Super Admin override raw 0-20); 100 points, pass 60 / written 45 / Sprechen 15; Hören audio plays once; no Übung mode. Details `module-registry.md` section 32.
- Production: 225-file overlay, backup `pre-goethe-a2-20261211-133434` (restore check ok), backend restart 13:37, frontend slot `.next-a` (`c1140b7d-20261211133833`), `goethe_a2_import` plan `1baa51e12afc` (10 tests filled), `goethe_a2_audio` plan `fac76cc3a277` (10 MP3 sha-equal to the originals, published). Read-only checks: public list / detail leak nothing, student view test 1 open + 2-10 locked + 29 000 UZS, 0 log errors, bots active. Tooling `D:\vz_tmp\work\a2_*` (logs `a2_*.log`); local tests: `test_goethe_a2.py` 11 + `test_goethe_a2_product.py` 7, `e2e/tests/goethe-a2.spec.ts` 4.
- NOT verified on production (no test users allowed): a real student run, AI grading of Schreiben / Sprechen, iOS Safari audio, microphone. First real attempt: watch `/admin/goethe-a2/attempts` and the backend log. Rollback: frontend `active.env.prev` + restart; files from `overlay-originals.tar` in the backup dir; tests were empty DRAFT placeholders before (DB restore only on request). Open owner decisions: A2 course owners get the tests free (default now)? admin A2 overview + audio page + A2 stats cards (not built)?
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
