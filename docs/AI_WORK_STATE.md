# AI work state (2026-12-09, overwrite each session)

## LOCAL ONLY, 2026-12-09: VIZU Dialog (AI voice conversations with VIZU-Bot) — NOT deployed, NOT pushed (owner spec forbids deploy / push / production migration)

- Built and tested locally: models + migration `c4f2a8d6e913` (applied only to the local test / e2e DBs), `services/dialog/` (engine, providers, pronunciation, answers, report, admin), five A1 dialogues, `/dialog` + `/dialog/[slug]` (SVG scenes + characters, recorder with VAD, auto-mic after the bot audio, retry flow, report), `/admin/dialog`. Docs: `docs/VIZU_DIALOG.md` (providers, credential NAMES, local setup, limitations), module-registry §30.
- Tests green: `test_dialog_core` 34, `test_dialog_engine` 30, `test_dialog_migration`, route protection + page management; unit 185; E2E `dialog.spec.ts` 12 (desktop + Pixel 7; fake microphone, mocked providers, real backend with typed answers). Full backend run: 1906 passed, only the 3 known failures (#33) after re-creating `vizu_gcr_mig` (TooManyColumns).
- NOT verified: any real TTS / STT / Azure call (no keys, no paid calls), real phone / iOS, Android WebView microphone grant. Pronunciation = text comparison unless Azure is configured.
- Pre-production validation done 2026-12-09 (local, docs + code only): provider adapters fixed (keys in headers not URLs, voice whitelists, Gemini 3.x model guard, Azure scripted-only + flat/nested parsing, Google voices `de-DE-Neural2-G/H`), +8 mocked provider tests (core 40, engine/migration unchanged; 72 passed), thin animation polish (CSS only; E2E NOT re-run). Section "Pre-production validation" in `docs/VIZU_DIALOG.md` = compatibility matrix, manual live-test procedure, cost estimate (prices unverified), device checklist, security review, migration rollback, overlay-87 script analysis (nothing executed).
- To ship later (owner decision): real-key test of Gemini TTS + chosen STT (+ Azure), then overlay with migration `c4f2a8d6e913`, `dialog_seed plan / apply`, frontend slot (the site sets no Permissions-Policy, so the microphone already works for Sprechen).

## OPEN from before: overlay 87 data scripts NOT applied on production (owner must allow)

- `goethe_a1_scale_100` (plan `53a082491f45`, 8 attempts) and `vizu_multilevel_level_bands` (plan `491410438abe`, 33 attempts, all upward): the auto-mode classifier blocked `apply` twice. Apply = `apply --confirm <id> --backup-dir <dir>`; result / certificate pages already use the new rules live.

## Deployed (not pushed to GitHub)

- Overlay 87 (level bands, Goethe A1 100 points, lenient Multilevel AI) and overlay 88 (VC part payment max 50 %, Shop catalog, My Products; migration `a3d8f5b2c7e1`), both 2026-12-09; overlays 82-86 on 2026-12-07/08 (Kreuzworträtsel part 2, Coin Shop promo codes, penguin, server upgrade). Details: `current-state.md`, `deploy-history.md`.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-88).
2. Server decisions: SSH keys only, restrict 443 to Cloudflare, non-root service user, reboot for the new kernel, CSP / X-Frame-Options.
3. Packages (A1->B1, A1->C1) do not accept the shop promo codes yet. Staff: VC courses per course, rewards / reconciliation tab; cash-out stays closed.
4. Checkout VC open decisions: PROMO products vs "no full VC", 50 % basis, books / online / teacher courses not in the catalog, 20 VC reward on part-paid orders.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token. 7 lesson Sprechen answers with AI evaluation OFF. Schreiben table gaps filled with the table's own pattern (replace when official numbers are known).
- Known failing local tests (unchanged): `test_a2_audio_manager` readiness, 2x `test_teacher_exams`; `battle-dashboard.spec.ts` "profile photo"; `medien-vinyl-player` needs ffmpeg.

## Local stack

At the end of the Dialog task: local PG :54329 stopped, `.next-e2e`, `backend/uploads`, `e2e/test-results` removed, :8000 / :3000 stopped, `frontend/tsconfig.json` restored.
