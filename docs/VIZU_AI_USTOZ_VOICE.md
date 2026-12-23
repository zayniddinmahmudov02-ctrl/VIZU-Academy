# VIZU AI Ustoz — offline voice mode

> **2026-12-23:** the student-facing voice panel of this document (offline knowledge answers) was replaced by the **VIZU-Teacher voice chat** (`services/ai_teacher/voice_chat.py`, see `docs/ai-context/module-registry.md` §25). The loopback worker (`vizu-voice`: German Piper TTS, Vosk STT fallback) is still the voice of VIZU-Teacher; the routes below and the admin knowledge CMS remain but have no student UI.

Status 2026-12-20: **LOCAL ONLY; not production-ready or deployed.** German Vosk/Piper, Uzbek Navai Whisper STT, SpeechBrain language ID, and Uzbek Gapiring Edge assets were exercised in a local worker. Uzbek speech-to-knowledge round-trip, systemd/cgroup enforcement and network-disconnected operation remain unproven. The detailed evidence and blockers are in [VIZU_AI_USTOZ_VOICE_READINESS.md](../VIZU_AI_USTOZ_VOICE_READINESS.md). Typed chat and VIZU Dialog were not changed.

## Architecture

```text
Browser microphone
  -> 16 kHz mono WAV (`features/voice-recorder/use-recorder.ts`, max ~28 s)
  -> authenticated /ai-teacher/voice/transcribe (main backend)
       -> loopback-only worker request with shared bearer token
  -> separate FastAPI worker process (`voice_worker.py`, one Uvicorn inference worker)
       -> auto: local SpeechBrain language ID, confidence-gated and fail-closed
       -> German: local Vosk model
       -> Uzbek: local Navai Whisper Small CT2 int8 model in a bounded child process
  -> authenticated /ai-teacher/voice/ask (answer language auto / German / Uzbek is independent)
       -> local IDF-weighted keyword retrieval + fuzzy matching
       -> reviewed German / Uzbek JSON knowledge entries
       -> clarification when no entry matches (no generated answer)
  -> authenticated /ai-teacher/voice/speak
       -> German: local Piper Thorsten Medium voice
       -> Uzbek: local Gapiring Edge v2 voice
  -> browser playback (speed / volume controls)
```

The voice service has no network provider or cloud fallback. Audio is handled transiently; Uzbek PCM is passed to the inference child over stdin and the transcript returned over stdout. Audio and transcripts are not stored. Voice turns and their topic context exist only in the open browser page; clearing the panel or reloading removes them. The daily AI Teacher question quota is shared with typed chat. Feedback logs only the known topic id, helpful flag, and fixed reason code.

The worker has its own loopback health endpoint and is described by `deploy/systemd/vizu-voice.service`. The unit is a template only: it was not installed or run under systemd on this Windows host. It requests `MemoryHigh=3G`, `MemoryMax=4G`, and restart-on-failure. The main backend returns an explicit unavailable error for voice STT/TTS when the worker or its shared token is not configured; typed chat does not depend on the worker.

## Current knowledge coverage

The recursive JSON corpus in `backend/app/services/ai_teacher/knowledge/` contains 61 starter entries covering selected A1–C1 grammar, cases and articles, verbs and tenses, connectors, Redemittel, German–Uzbek everyday vocabulary, Goethe/telc/Multilevel orientation, and Lesen/Hören/Schreiben/Sprechen strategies. Admin CMS at `/admin/ai-teacher/voice-knowledge` reads staff-only and writes by content editors; the first edit copies the full starter catalog into existing `app_settings` key `ai_teacher_voice_knowledge`, with an audit entry for each create/edit/delete. No migration is needed. The 61 source files are preserved. This remains a curated starter corpus, not complete course content or an official exam bank. A missing or low-match topic gets a clarification rather than an invented answer.

## Model choices and measured support

| Component | Current choice | Local evidence |
|---|---|---|
| German STT | Vosk `vosk-model-small-de-0.15` | Six FLEURS German clips through the worker/proxy: WER 20.80%, CER 8.89%, mean 0.865 s, P95 0.965 s. This is a small validation set, not learner/dialect certification. |
| Uzbek STT | Navai Whisper Small Uzbek, CT2 int8 | Six Uzbek FLEURS clips: WER 18.69%, CER 7.92%, mean 4.543 s, P95 4.917 s. Limited corpus; dialect/noise quality not established. |
| Audio language ID | SpeechBrain VoxLingua107 ECAPA | 5/6 German and 5/6 Uzbek clips identified; one clip per language abstained below 0.8 confidence, with no wrong recognizer route in this set. |
| German TTS | Piper `de_DE-thorsten-medium` | Real local synthesis returned mono 22.05 kHz PCM WAV. Cold call 0.788 s; three warm calls mean 0.142 s. No human listening/MOS evaluation was performed. |
| Uzbek TTS | Gapiring Edge v2, `gapiring==0.2.1` | Real local synthesis returned mono 24 kHz PCM WAV. Cold call 1.140 s; three warm calls mean 0.647 s. No human listening/MOS evaluation was performed. |

Model asset sizes, SHA256 values, source/license links, and the complete audio/stress results are in [VIZU_AI_USTOZ_VOICE_READINESS.md](../VIZU_AI_USTOZ_VOICE_READINESS.md). Assets are kept under `D:\vz_tmp\models\ai-teacher-voice`; they are not checked into the repository.

## Resource and release limits

- Audio upload is capped at 3,000,000 bytes and decoded audio at 30 seconds. MIME, file signature and duration are checked; audio and transcripts remain transient.
- One inference at a time, at most nine queued requests, and a 45-second queue wait. Calls beyond capacity receive 503 `VOICE_BUSY`. Uzbek Whisper subprocesses have a 45-second timeout; model files are size-limited; Vosk/Piper/Gapiring/LID load lazily.
- The worker refuses new inference when observed RSS or available cgroup current usage reaches 3 GiB. The latest local worker process-tree peak was 1,875.7 MiB during stress. This process-level observation is **not** a hard 4 GiB guarantee.
- `deploy/systemd/vizu-voice.service` requests `MemoryHigh=3G` and `MemoryMax=4G`, but was not installed or run. No cgroup `memory.max` was available; `memory_limit_enforced=false`. Do not enable `AI_TEACHER_VOICE_MEMORY_STRESS_TESTED` until actual cgroup limits and post-stress evidence are verified.
- The latest local stress batches returned 1/1, 2/2, 5/5 and 10/10 successes; 10-user wall time was 49.83 s. Correct nearest-rank P95 was not retained, and this did not run under a verified cgroup cap.
- The local worker used `HF_HUB_OFFLINE=1` and synthesized with local assets. A host-wide network-disconnection test was not performed.
## API

All voice routes require `get_current_user` and are mounted bare and under `/api/v1`:

- `GET /ai-teacher/voice/status`, `GET /ai-teacher/voice/languages`
- `POST /ai-teacher/voice/transcribe` (multipart `audio`, `language=auto|de|uz`)
- `POST /ai-teacher/voice/ask` (`message`, `language=auto|de|uz` for the answer, optional known `previous_topic`; local corpus only). The UI has separate input and answer-language selectors; `auto` follows the recognized question language on each turn.
- `POST /ai-teacher/voice/speak` (`text`, `language=de|uz`; normal-speed WAV response; playback speed is controlled in the browser)
- `POST /ai-teacher/voice/feedback` (`topic`, `helpful`, optional fixed reason)
- Admin `GET /admin/ai-teacher/voice/knowledge` (staff read); `POST`, `PUT /{id}`, `DELETE /{id}` require content-editor access and audit the changed entry id.

## Local setup

The local validation used `DIALOG_VOSK_MODEL_PATH`, `DIALOG_PIPER_MODEL_DIR`, `AI_TEACHER_VOICE_GAPIRING_MODEL_DIR`, `AI_TEACHER_VOICE_UZBEK_MODEL_DIR`, and `AI_TEACHER_VOICE_LANGUAGE_ID_MODEL_DIR`, plus the authenticated loopback worker settings. `tokenizers==0.23.3` is pinned for compatibility with Gapiring 0.2.1. Models are not downloaded by the application. Do not configure cloud fallbacks or expose the worker outside loopback.

Uzbek STT and audio language ID are locally enabled, but production readiness requires larger Uzbek Latin, dialect and noise evaluation. For Linux staging, install the systemd template only after review and verify `memory.high`/`memory.max` from the worker's actual cgroup before claiming enforcement. Neither systemd nor cgroup setup was exercised here.

## Validation and readiness

The voice/page-registration backend checks pass: 37 tests, 2 warnings, 3 subtests. Earlier in this task, frontend TypeScript, changed-file ESLint and 204 frontend unit tests passed; they were not rerun for this documentation update. A local worker passed health/auth checks and produced German/Uzbek STT and TTS outputs. See [VIZU_AI_USTOZ_VOICE_READINESS.md](../VIZU_AI_USTOZ_VOICE_READINESS.md) for all test evidence.

**Not ready for production:** useful Uzbek knowledge round-trip is incomplete; noisy German WER was 64.29%; Uzbek dialect/accent and subjective TTS quality were not evaluated; mixed-language round trips and true offline-network operation were not tested; stress P95 was not retained; systemd/cgroup hard enforcement and the complete backend suite were not tested. No production access, migration, deployment or restart occurred.
