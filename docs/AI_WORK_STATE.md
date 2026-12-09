# AI work state (2026-12-09, overwrite each session)

## DEPLOYED 2026-12-09: overlay 91 (Dialog 422 fix, reject APPROVED payments, "Daraja Aniqlash") — not pushed to GitHub

- Owner: "Dialog kamchiliklarini ham bartaraf qilib deploy qil". 18 files, migration `e7b3d1a94c25` (nullable `subscription_orders.previous_status`) applied, backend restart 09:27 (0 errors), slot `.next-b` (`c1140b7d-20261209092828`), 20 URLs 200, anon reject 401, bots active. Backup `/var/backups/vizu/pre-dialogfix-20261209-091820` (restore check 237 tables, 0 differing). Tooling `D:\vz_tmp\work\pd_*`.
- Dialog 422 root cause: shared axios JSON default turned the FormData into JSON; fixed in `dialog-service.ts` (+ `rejected` notice). `/users/me` 401 unrelated. NOT verified on production: a real student recording (no test users on production), real speech / phones.
- Payments: APPROVED -> REJECTED (`lifecycle.reject_approved`, audit `order_approval_rejected`, no bank refund, not counted toward the 3-rejection block). Not covered by a test: VC give-back and `review_flags` != [] on the reject path (shared refund code).
- Tests before the deploy: backend full 1963 passed / 3 known failures, unit 185, tsc + eslint clean, E2E `payment-reject-approved` 6/6. Known failures unchanged: `battle-dashboard` "profile photo"; stale `multilevel-premium` test 1.
- Open: proposed (not applied) `.claude` subagent model settings, see the chat.

## DEPLOYED 2026-12-09: VIZU Dialog (overlay 89) — not pushed to GitHub

- Overlay 90 (frontend only, same day): dashboard tile "VIZU-Dialogen" -> `/dialog` (`learning-tools.tsx`), slot `.next-a`, backup `pre-dialogen-tile-20261209-101810`.
- Owner: "kalit kiritib keyin deploy qil". 58 files, migration `c4f2a8d6e913` (7 `dialog_*` tables) applied, 5 A1 topics seeded + published (`dialog_seed` plan `d01955cd3641`), backend restart 01:37 (health 200, 0 errors), frontend slot `.next-b` (`c1140b7d-20261209013304`), pages `/dialog`, `/admin/dialog` 200, anon API 401, bots active. Backup `/var/backups/vizu/pre-dialog-20261209-012700` (restore check 230 tables, 0 differing; also `env.before-gemini-key`). Tooling `D:\vz_tmp\work\dg_*`.
- The owner's NEW Gemini key replaced `GEMINI_API_KEY` in the server `.env` (it is also the key of every other site AI job). Live check on the server: Gemini TTS -> WAV -> STT round trip OK (the style prefix is not spoken).
- Provider adapters were corrected before the deploy (keys in headers, voice whitelists, Gemini 3.x model guard, Azure only with a reference text). Full validation notes, live-test procedure, cost estimate, device checklist, security + migration + overlay-87 script review: `docs/VIZU_DIALOG.md`.
- NOT verified: a real student / phone / iOS / Android app microphone, OpenAI / Google TTS, Groq / OpenAI STT for dialogs, Azure (`DIALOG_PRONUNCIATION_PROVIDER=none`: pronunciation = text comparison). E2E not re-run after the CSS-only animation polish. The pasted key is in this chat's history: the owner may rotate it later.

## OPEN: overlay 87 data scripts NOT applied on production (owner must allow)

- `goethe_a1_scale_100` (plan `53a082491f45`, 8 attempts) and `vizu_multilevel_level_bands` (plan `491410438abe`, 33 attempts, all upward): apply = `apply --confirm <id> --backup-dir <dir>`, re-plan first, run off-peak (the Goethe plan locks attempt rows `FOR UPDATE`). Safe order in `docs/VIZU_DIALOG.md` ("Overlay-87 data scripts").

## Deployed (not pushed to GitHub)

- Overlays 87 (level bands, Goethe 100), 88 (VC part payment max 50 %, Shop catalog, My Products), 89 (VIZU Dialog), all 2026-12-09; overlays 82-86 on 2026-12-07/08. Details: `current-state.md`, `deploy-history.md`.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-89).
2. Dialog: listen to the five dialogues on a phone, watch the first students in `/admin/dialog` statistics, tune thresholds; decide on Azure / a second TTS provider.
3. Server decisions: SSH keys only, restrict 443 to Cloudflare, non-root service user, reboot for the new kernel, CSP / X-Frame-Options.
4. Packages (A1->B1, A1->C1) do not accept the shop promo codes yet. Checkout VC open decisions (PROMO products, 50 % basis, books / online / teacher courses, 20 VC reward on part-paid orders).

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token. 7 lesson Sprechen answers with AI evaluation OFF. Schreiben table gaps filled with the table's own pattern.
- Known failing local tests (unchanged): `test_a2_audio_manager` readiness, 2x `test_teacher_exams`; `battle-dashboard.spec.ts` "profile photo"; `medien-vinyl-player` needs ffmpeg.

## Local stack

Local PG :54329 stopped, `backend/uploads` removed, no `.next-e2e` / `e2e/test-results` left from the Dialog work.
