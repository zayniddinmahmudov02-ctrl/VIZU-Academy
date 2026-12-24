# AI work state (2026-12-23, overwrite each session)

## A1 book edition — lesson 1 sample (2026-12-24, LOCAL ONLY, branch `a1-buch-edition`, uncommitted)

- Done: lesson 1 (book pp. 3-22) imported into the local copy DB `vizu_a1buch_local` (template of `vizu_gcr_e2e`; backup `D:\vz_tmp\work\a1_book\backup\`), shown at http://127.0.0.1:3000 (student `a1buch_student@example.com`, local test only). Tests: `test_vizu_a1_buch_edition`, `test_lms_unit`, 268 related backend tests, 213 frontend unit tests, tsc / eslint clean.
- Waiting for the owner's "ma'qul" before lessons 2-14. Decision made: Wiederholung 1-4 = own small section (not built; needs design, audio A1-T1..T4).
- Open / unverified: book pages 24-332 not read yet; real phone not tested (Pixel 7 emulation only); A2 green and B1 orange (owner palette) give white-on-button 3.4:1 (A1 4.9, B2 5.8, C1 5.5), text on the light background is dark (16:1); local-only race `uq_student_progress_user_lesson` on parallel first visits (old code, not changed); Frage max_duration 300 s is the recorder cap, not from the book.

## E-books (DEPLOYED 2026-12-23 as `ff6b3b09`, migration `e5b7c9d1f3a2`, slot `.next-b`, not pushed)

- `/e-books`: Bibliothek card + shelf VIZU-BOOKS JAVONI (A1–C1, `access_type COURSE`, Tayyorlovda / locked / open); admin Bibliothek "Mit Kurs", PDF ≤ 1 GB chunked. Backup `pre-deploy-ff6b3b09-20261223-172013`. Open: owner uploads the level books (admin → Medien → Bibliothek); not verified with a real student who bought a course; local `medien.spec` bulk-song test fails on song duration (ffprobe, unrelated).

## Dashboard: 12 equal animated cards (DEPLOYED 2026-12-23 as `e55d8901`, frontend only, not pushed)

- Wallet card, quick buttons and learning-tools removed; one grid of 12 cards with SVG pictures (`hub-art.tsx`), uz/de/en/ru texts. Backup `/var/backups/vizu/pre-deploy-e55d8901-20261223-141644`, slot `.next-b`. E2E dashboard specs updated and passed locally; stale / unrelated failures: battle profile-photo leaderboard, learning-assist AI injection (needs a provider, 503 locally).

## VIZU Dialog removed + more free AI providers (DEPLOYED 2026-12-23 as `d48e041c`, not pushed)

- Dialog UI / routers / services / settings / tests deleted; DB tables, migrations and the coin rule kept (student data). Shared code moved to `services/voice_local/` and `features/voice-recorder/`. Details: `module-registry.md` §30.
- `ai_failover` got a `sambanova` entry (`SAMBANOVA_API_KEY`, `SAMBANOVA_MODEL` empty = off). Keys added to the server `.env` 2026-12-23: Cerebras (`gpt-oss-120b`, 0.3 s, works) and OpenRouter (`google/gemma-4-31b-it:free`, often HTTP 429 = shared free pool; `nemotron-3-ultra...:free` answered in 12 s). Chain now groq, cerebras, openrouter, mistral (402). Still open: NVIDIA, SambaNova keys. The repo default `OPENROUTER_MODEL` changed to the gemma model (the old llama-3.3 `:free` id no longer exists), not deployed.
- Open: optional later migration to drop the 7 `dialog_*` tables (needs verified backup + owner decision).

## VIZU-Teacher voice chat (DEPLOYED 2026-12-23, not pushed)

- `/ai-teacher`: tabs "Matnli chat" / "Ovozli chat". Voice = blue stage (16:9 computer, 9:16 phone), laptop with the VIZU-Teacher robot (8 emotions) and logo; the old offline-knowledge voice panel is removed (its backend routes, the worker and the admin CMS stay).
- Turn = learner WAV -> Groq Whisper for German, Gemini flash-lite audio for Uzbek (Whisper cannot recognise Uzbek: measured), Vosk worker last -> LLM JSON {german, uzbek, correction, emotion} (Groq first, Gemini last) -> Piper German TTS -> one JSON answer. Teacher always speaks German; modes talk / exam / coach / role; levels A1-C1. Limit 20 min per Tashkent day (`ai_teacher_voice_usage`, migration `d1f6a3c9e8b2`). Nothing stored.
- Deploy: commit `95464158` (bundle, ref `refs/vizu/deploy-20261223b`), backup `/var/backups/vizu/pre-deploy-95464158-20261223-015741`, slot `.next-b` (follow-up `df262fe9`: text/voice switch pinned under the header while the chat scrolls, JS-pinned because `<main>` is an overflow container so CSS sticky fails), previous `.next-a`. Voice worker `vizu-voice` ENABLED (German only, loopback). Rollback: `active.env.prev`; migration additive.
- Checks: tsc, eslint, 210 unit tests, voice backend tests, local E2E 10/10 (API stubbed, fake mic), full backend 2220 passed / 7 failed (all known #33 test-DB state). Production: anonymous 401, capabilities all true, Groq reply 0.2-0.6 s.
- DE / UZ switch DEPLOYED 2026-12-23 (`09d044fc` + backend fixes up to `496cd26e`; worker env backup `/var/backups/vizu/voice-worker.env.before-uz-*`). Uzbek TTS ~ real time on this server (threads=2 best; 3-4 threads are slower), so a UZ turn takes about 8 s: UZ = Uzbek explanation spoken with the Gapiring voice, then the German phrase; `reply_lang` form field, `clips` in the answer, `tts_uz` in status. Needs on the server: `gapiring==0.2.1` + `tokenizers==0.23.3` (pip --no-deps), model dir (113 MB, CC BY 4.0) in `/opt/vizu/models/gapiring-edge`, `AI_TEACHER_VOICE_GAPIRING_MODEL_DIR` in `/etc/vizu/voice-worker.env`, restart `vizu-voice`.
- Open: not tested with a real student / phone microphone. Providers: mistral 402, Gemini 503 at the check, so a Groq outage means slow or failed turns (one 25 s outlier seen). Uzbek speech goes to Gemini (third party, UI privacy note); the Uzbek answer is a written subtitle, not voiced (no Uzbek TTS on the server). Receipt PNGs in repo-root `app/protected_storage/payment-proofs/` = personal data in git (owner to decide). Owner has to push (GitHub Desktop); server is ahead of origin.
- SSH: `C:\Windows\System32\OpenSSH\ssh.exe` with the agent (passphrase key).
