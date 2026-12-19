# AI work state (2026-12-20, overwrite each session)

## AI Teacher offline voice remediation (LOCAL ONLY; deployment blocked)

- Local assets in `D:\vz_tmp\models\ai-teacher-voice`: German Vosk/Piper, Navai Uzbek Whisper Small CT2 int8, SpeechBrain VoxLingua107 LID, Uzbek Gapiring Edge v2. Model hashes/licenses/results: `VIZU_AI_USTOZ_VOICE_READINESS.md`.
- FLEURS n=6 through the worker: DE WER/CER 20.80/8.89%, mean 0.865 s; UZ 18.69/7.92%, mean 4.543 s. LID correct 5/6 per language; the remaining clips abstained below 0.8 confidence.
- German synthetic speech completed a local knowledge/TTS round-trip. Uzbek STT worked on six clips, but the useful Uzbek knowledge round-trip failed: ASR dropped grammar terms and retrieval returned clarification.
- 1/2/5/10 local stress batches all succeeded; means 5.115/7.487/15.047/27.231 s; 10-user wall time 49.83 s. Correct nearest-rank P95 not retained. Process-tree peak RSS 1,875.7 MiB; not proof of cgroup enforcement.
- `MemoryHigh=3G` / `MemoryMax=4G` exist in the unit template only. Windows has no `memory.max`; `memory_limit_enforced=false`. True network-disconnected operation remains untested.
- Separate loopback-authenticated worker and audited CMS preserve all 61 JSON entries; no migration. Typed AI chat and VIZU Dialog unchanged.
- Focused voice + page-registration tests: 37 passed, 2 warnings, 3 subtests. Frontend TS, ESLint and 204 unit tests passed earlier, not rerun. Full backend/browser suites not run.
- No production access, backup, reconciliation, deployment, restart or migration. Do not deploy until the Uzbek useful round-trip, cgroup stress, offline, P95 and full validation gates pass.
