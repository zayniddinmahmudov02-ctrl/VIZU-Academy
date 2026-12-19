# VIZU AI Teacher Voice — Production Deployment Report

**Decision: BLOCKED — no production connection or deployment was attempted (updated 2026-12-20).**

Local Uzbek STT and German/Uzbek audio-language detection are now integrated, and the latest local 10-user batch succeeded. Deployment remains blocked because the Uzbek speech-to-knowledge round-trip did not produce a verified answer, P95 stress latencies were not retained, hard cgroup enforcement and network-disconnected operation are unproven, and full test/build gates have not run. No production backup, source reconciliation, deployment or server check was attempted. Do not treat any production backup or deployment as complete.

The local model, license, checksum and audio evidence is in [VIZU_AI_USTOZ_VOICE_READINESS.md](./VIZU_AI_USTOZ_VOICE_READINESS.md).

## Production and backup status

| Required step | Status | Result |
|---|---|---|
| Connect to production / read-only pre-check | **NOT TESTED** | No SSH connection or production command was run. |
| Inventory all 1,352 tracked modified/deleted and untracked entries | **NOT TESTED** | No production worktree inventory was taken. The count from the request was not independently verified. |
| Full worktree backup including secrets/configuration, restricted permissions, archive integrity and file-count check | **NOT TESTED** | No production backup was created. The earlier backup of six conflict files is not treated as sufficient. |
| PostgreSQL dump and scratch restore/row-count validation | **NOT TESTED** | No database backup or restore test was run. |
| Backup restore validation | **NOT TESTED** | No restore was attempted. |
| Backup location | **N/A** | No backup exists from this deployment attempt. |

This satisfies the stop condition: no production file was deleted or overwritten, and no service or database was changed.

## Source reconciliation

| Item | Status | Result |
|---|---|---|
| Requested source commit | **NOT TESTED** | `df8f3cca3f6989f741b20a538349ae0c8e1080b1` was not fetched, checked out, or compared. |
| Production HEAD / `origin/main` / working tree | **NOT TESTED** | No production Git commands were run. |
| 1,352 production changes compared with commits | **NOT TESTED** | No diff or file catalog was produced; unknown changes were not touched. |
| Pull, overlay or push | **NOT RUN** | No source was transferred or applied. |

## Voice model and audio evidence

These are **local development results**, not production results. Assets are in external scratch storage and were not installed on the VPS.

| Check | Status | Result |
|---|---|---|
| German offline STT | **PASS — limited local test** | Six FLEURS clips through the worker/proxy: WER 20.80%, CER 8.89%, mean 0.865 s, P95 0.965 s. |
| German offline TTS | **PASS — local synthesis only** | Piper generated a valid 22.05 kHz mono WAV. No human listening/MOS test. |
| Uzbek offline STT / Uzbek Latin recognition | **PASS — limited local test** | Navai Whisper Small Uzbek, CT2 int8, six FLEURS clips: WER 18.69%, CER 7.92%, mean 4.543 s, P95 4.917 s. Dialect/noise quality is unproven. |
| Uzbek offline TTS | **PASS — local synthesis only** | Gapiring Edge v2 generated a valid 24 kHz mono WAV. No human listening/MOS test. |
| German audio → transcript → knowledge answer → German audio | **PASS — limited local round-trip** | A synthetic Piper German input completed through local STT, the knowledge entry and Piper output. |
| German audio → explicitly selected Uzbek answer → Uzbek audio | **PASS — limited local path** | A German FLEURS clip and explicit Uzbek answer selection produced Gapiring audio. |
| Uzbek audio → transcript | **PASS — limited local test** | Six Uzbek FLEURS clips were transcribed with the locally installed Navai model. |
| Uzbek audio → useful knowledge answer → Uzbek audio | **FAIL / NOT COMPLETED** | A model-generated Uzbek question lost key German grammar terms in ASR; retrieval found no verified topic and returned its clarification fallback. |
| Uzbek audio → explicitly selected German answer → audio | **NOT TESTED end to end** | No successful useful knowledge path was established for this direction. |
| Automatic audio language detection | **PASS — limited local test** | SpeechBrain VoxLingua107 identified 5/6 German and 5/6 Uzbek clips; the other two were rejected below the confidence threshold rather than misrouted. |
| Noisy German sample | **FAIL — quality** | One sample at 15 dB SNR had WER 64.29%. |
| Long and empty input | **PASS — limited local checks** | A 26.42-second clip was accepted; empty audio returned 422. |
| Mixed-language speech | **NOT TESTED** | No real mixed-language clip was run. |
| Network-disconnected operation | **NOT TESTED** | Local synthesis succeeded with `HF_HUB_OFFLINE=1`; the host network was not disconnected. |
| Model licensing and checksums | **PASS — local assets only** | See the readiness report for sources, license terms and verified SHA256 values. No production model assets were installed. |

## Worker, RAM and capacity

| Check | Status | Result |
|---|---|---|
| Local separate worker, loopback and token authentication | **PASS — local process only** | Health, internal authentication and backend proxy paths were exercised. |
| Production `vizu-voice.service` installation and restart policy | **NOT TESTED** | The local unit template specifies `User=vizu`, `Restart=on-failure`, `MemoryHigh=3G` and `MemoryMax=4G`; it was not installed or run on production. |
| Production `memory.max` / cgroup hard limit | **NOT TESTED** | No production cgroup value was read. Local Windows had no cgroup; `memory_limit_enforced=false`. |
| Health monitoring and log rotation | **NOT TESTED** | The worker exposes a local health route, but production systemd monitoring and journald rotation were not inspected. |
| Local worker memory observation | **PASS — observation only** | Process-tree peak RSS 1,875.7 MiB during the latest stress run; aggregate CPU 171.89 seconds. This is not cgroup enforcement or a 4 GiB stress proof. |
| 1-user load | **PASS — local** | 1/1 succeeded; mean 5.115 s. |
| 2-user load | **PASS — local** | 2/2 succeeded; mean 7.487 s. |
| 5-user load | **PASS — local requests** | 5/5 succeeded; mean 15.047 s. |
| 10-user load | **PASS — local requests only** | 10/10 succeeded; mean 27.231 s; batch wall time 49.83 s. |
| Stress P95 | **NOT VERIFIED** | The prior calculation used an invalid floor-index method; raw per-request timings were not retained to recompute nearest-rank P95. |
| Typed chat isolation / VIZU Dialog regression | **NOT TESTED in production** | Their source paths were not changed in the local voice work, but no production smoke or full end-to-end regression was run. |

## Pre-deploy checks and deployment steps

| Check / action | Status | Result |
|---|---|---|
| Focused backend voice + page-registration tests | **PASS — local** | 37 passed, 2 warnings, 3 subtests. |
| Frontend 204 unit tests, TypeScript and changed-file ESLint | **PASS — earlier local run** | Passed in the preceding local validation; not rerun as part of this deployment gate. |
| Full backend suite | **NOT TESTED** | No full-suite result is claimed. |
| Production backend/frontend build | **NOT TESTED** | No production build was prepared. |
| API integration/authentication | **PASS — local only** | Worker auth and proxy tests passed locally; production API was not accessed. |
| Database migration review/application | **NOT TESTED / NOT RUN** | No production migration command was run. |
| Frontend A/B deployment, backend restart or voice-service start | **NOT RUN** | No production service was restarted or changed. |
| Nginx configuration and production health/smoke checks | **NOT TESTED** | No production checks were run. |
| Production login, AI Teacher, typed chat, VIZU Dialog and Voice AI | **NOT TESTED** | No production UI/API test was performed. |
| Production logs | **NOT TESTED** | No production logs were read. |
| Rollback | **NOT RUN / NOT APPLICABLE** | Nothing was deployed, so no rollback was needed. No new rollback backup exists. |

## Files and changes

- Production files, database, services, Nginx and frontend slots changed: **none**.
- Source commit applied: **none**.
- Local changes include `backend/app/services/ai_teacher/voice.py`, `voice_stt_worker.py`, `backend/app/core/config.py`, `backend/requirements.txt`, and `backend/tests/test_ai_teacher_voice.py`; related local documentation was updated. These changes were not applied to production.
- The 61 knowledge JSON entries and `app_settings`-based CMS remain local code/data; no migration was run.

## Stop conditions and next prerequisites

Do not deploy until all of these are resolved:

1. Improve Uzbek speech-to-knowledge matching and complete both Uzbek answer-language round trips with verified content; test accents/dialects and noisy input on an annotated set.
2. Complete a true network-disconnected run for model loading, STT, knowledge and TTS.
3. On isolated Linux staging, install the worker and confirm its actual cgroup `memory.high=3G` and `memory.max=4G`; repeat stress and retain correct nearest-rank P95.
4. Pass full backend/frontend tests, TypeScript, ESLint, build and API/UI regression gates.
5. Only then perform read-only production source reconciliation and create/restore-check the complete worktree and PostgreSQL backups. If either backup fails, stop.

**Final status: deployment blocked.** No production-ready claim is made.
