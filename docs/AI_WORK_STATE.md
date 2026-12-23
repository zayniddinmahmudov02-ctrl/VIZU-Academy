# AI work state (2026-12-23, overwrite each session)

## VIZU-Teacher voice chat (DEPLOYED 2026-12-23, not pushed)

- `/ai-teacher`: tabs "Matnli chat" / "Ovozli chat". Voice = blue stage (16:9 computer, 9:16 phone), laptop with the VIZU-Teacher robot (8 emotions) and logo; the old offline-knowledge voice panel is removed (its backend routes, the worker and the admin CMS stay).
- Turn = learner WAV -> Groq Whisper (Vosk worker fallback) -> LLM JSON {german, uzbek, correction, emotion} (Groq first, Gemini last) -> Piper German TTS -> one JSON answer. Teacher always speaks German; modes talk / exam / coach / role; levels A1-C1. Limit 20 min per Tashkent day (`ai_teacher_voice_usage`, migration `d1f6a3c9e8b2`). Nothing stored.
- Deploy: commit `95464158` (bundle, ref `refs/vizu/deploy-20261223b`), backup `/var/backups/vizu/pre-deploy-95464158-20261223-015741`, slot `.next-a`, previous `.next-b`. Voice worker `vizu-voice` ENABLED (German only, loopback). Rollback: `active.env.prev`; migration additive.
- Checks: tsc, eslint, 210 unit tests, voice backend tests, local E2E 10/10 (API stubbed, fake mic), full backend 2220 passed / 7 failed (all known #33 test-DB state). Production: anonymous 401, capabilities all true, Groq reply 0.2-0.6 s.
- Open: not tested with a real student / phone microphone. Providers: mistral 402, Gemini 503 at the check, so a Groq outage means slow or failed turns (one 25 s outlier seen). Uzbek speech depends on Groq Whisper (third party, UI privacy note). Receipt PNGs in repo-root `app/protected_storage/payment-proofs/` = personal data in git (owner to decide). Owner has to push (GitHub Desktop); server is ahead of origin.
- SSH: `C:\Windows\System32\OpenSSH\ssh.exe` with the agent (passphrase key).
