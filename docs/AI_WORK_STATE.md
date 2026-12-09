# AI work state (2026-12-09, overwrite each session)

## DEPLOYED 2026-12-09: overlay 94 (Dialog small flaws accepted + 10 VC per dialog) — not pushed to GitHub

- Owner: "kichik kamchilik bo'lsa ham to'g'ri deb qabul qilsin, har bir dialog uchun 10 vc to'lansin", then "deploy qil" (the first deploy attempt was blocked by the permission classifier until that explicit word). 18 files, migration `d9a3f6b1c8e2` (one INSERT: rule `dialog_completed` 10 VC active), backend restart 17:01 (0 errors), frontend `.next-b` (`c1140b7d-20261209165212`). Backup `/var/backups/vizu/pre-dialogvc-20261209-164849` (restore check 0 differing). Tooling `D:\vz_tmp\work\vl_*`.
- Behaviour: `allowed_errors` = 1 (Admin -> Dialog, 0 = strict) forgives one wrong / missing word; the reward is once per student and topic (5 topics = max 50 VC), no backfill; to pay every completion change the event reference in `coin/hooks.dialog_completed` (see `docs/VIZU_DIALOG.md`).
- Tests: full backend 1987 passed / 3 known failures, tsc + eslint clean. NOT verified: a real student finishing a dialog on production (no test users there; watch `coin_reward_events` with `event_type = 'dialog_completed'`), E2E, the effect of leniency on the measured accuracy sets.
## DEPLOYED 2026-12-09: overlay 93 (offline Piper bot voice, Dialog skip button) — not pushed to GitHub

- Owner report: "mikrofon yo'qolib qolyabti, 2-5 mavzularda ovoz yo'q"; then "to'liq optimal deploy qil". Root cause: Gemini TTS free quota (HTTP 429 / timeouts, 9 of 19 audio requests 503, only 4 lines cached); the mic panel only shows after the bot finished and every failing line waited up to 40 s. Fix: provider `piper` (`local_tts.py`, voice `de_DE-thorsten-medium` in `/opt/vizu/models/piper`), `.env` `DIALOG_TTS_PROVIDER=piper` (Gemini = fallback), skip button `dialog-skip-speech`, audio wait 15 s.
- 12 files, no migration. Backend restart 15:39 (0 errors), frontend slot `.next-a` (`c1140b7d-20261209153822`). Backup `/var/backups/vizu/pre-piper-20261209-153226` (restore check 0 differing; `env.backup2`; the 6 old cached Gemini-voice files moved there). Tooling `D:\vz_tmp\work\vp_*`. Server check: synthesis through the real chain = piper, 113 KB wav in 1.7 s (first call after restart).
- NOT verified: a real student session after the fix (no test users on production) and phones; the voice is male now. E2E was not re-run (tsc + eslint clean, unit tests 99 passed under production-like env values). Watch `journalctl -u vizu-backend | grep "dialog tts"` for `provider=piper`.
## DEPLOYED 2026-12-09: overlay 92 (offline Vosk speech recognition for Dialog) — not pushed to GitHub

- Owner: "hech qanday ai siz ovozni aniqlaydigan ... tizim yarat, deploy qil, necha foiz to'g'riligi ko'rsatilsin". 9 files, NO migration, no frontend change. Server: `vosk==0.3.45` (+ 5 small deps) in the venv, model `/opt/vizu/models/vosk-model-small-de-0.15`, `.env` `DIALOG_STT_PROVIDER=vosk`, `DIALOG_TUTOR_ENABLED=false` (Gemini judge off). Restart 10:14 (health 200, 0 errors, anon 401, bots active). Backup `/var/backups/vizu/pre-vosk-20261209-100229` (restore check 0 differing, `env.backup`). Tooling `D:\vz_tmp\work\vk_*`.
- Measured (same numbers locally and on the server; details + method in `docs/VIZU_DIALOG.md`, CLI `app.scripts.dialog_stt_eval`): 167 short native Tatoeba sentences: word accuracy 91.5 %, accepted at once 83.2 %; 120 long FLEURS sentences: 79.2 % / 93.3 %; wrong sentence accepted 0 %. Real learner speech (Uzbek accent, phones) NOT measured: needs consented recordings. TTS (bot voice) still uses Gemini.
- NOT verified on production: a real student answer end to end (no test users there); only `providers.transcribe` with silence. Rollback: restore the two `.env` values + restart.
- Open (owner): `.claude` subagent model proposals (haiku env var / `explore.md`); whether to connect Claude Haiku as tutor judge.
## Earlier today (all deployed, not pushed): overlays 89-91

- Overlay 91: Dialog 422 fix (axios multipart), APPROVED -> REJECTED payments, "Daraja Aniqlash"; migration `e7b3d1a94c25`; backup `pre-dialogfix-20261209-091820`; slot `.next-b`. Overlay 90: dashboard tile "VIZU-Dialogen". Overlay 89: VIZU Dialog (migration `c4f2a8d6e913`, 5 A1 topics, new Gemini key in the server `.env`, backup `pre-dialog-20261209-012700`). Details: `current-state.md`, `deploy-history.md`, `docs/VIZU_DIALOG.md`.
- NOT verified: a real student / phone / app microphone, OpenAI / Google TTS, Groq / OpenAI STT for dialogs, Azure (pronunciation = text comparison). Not covered by a test: VC give-back on the reject-approved path. The pasted Gemini key is in an old chat history: the owner may rotate it.
## OPEN: overlay 87 data scripts NOT applied on production (owner must allow)

- `goethe_a1_scale_100` (plan `53a082491f45`, 8 attempts) and `vizu_multilevel_level_bands` (plan `491410438abe`, 33 attempts, all upward): apply = `apply --confirm <id> --backup-dir <dir>`, re-plan first, run off-peak (the Goethe plan locks attempt rows `FOR UPDATE`). Safe order in `docs/VIZU_DIALOG.md` ("Overlay-87 data scripts").

## Deployed (not pushed to GitHub)

- Overlays 87 (level bands, Goethe 100), 88 (VC part payment max 50 %, Shop catalog, My Products), 89-93 (Dialog), all 2026-12-09; overlays 82-86 on 2026-12-07/08. Details: `current-state.md`, `deploy-history.md`.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-93).
2. Dialog: listen to the five dialogues on a phone, watch the first students in `/admin/dialog` statistics, tune thresholds; decide on Azure / a second TTS provider.
3. Server decisions: SSH keys only, restrict 443 to Cloudflare, non-root service user, reboot for the new kernel, CSP / X-Frame-Options.
4. Packages (A1->B1, A1->C1) do not accept the shop promo codes yet. Checkout VC open decisions (PROMO products, 50 % basis, books / online / teacher courses, 20 VC reward on part-paid orders).

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token. 7 lesson Sprechen answers with AI evaluation OFF. Schreiben table gaps filled with the table's own pattern.
- Known failing local tests (unchanged): `test_a2_audio_manager` readiness, 2x `test_teacher_exams`; `battle-dashboard.spec.ts` "profile photo"; `medien-vinyl-player` needs ffmpeg.
