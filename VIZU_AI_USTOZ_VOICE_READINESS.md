# VIZU AI Ustoz Voice — Readiness Report

**Result: NOT PRODUCTION READY (updated 2026-12-20).** Uzbek STT and German/Uzbek language identification are now integrated and exercised locally, but the useful Uzbek knowledge round-trip is still incomplete. Ten concurrent requests succeeded in the latest local stress run, but no Linux cgroup enforcement or network-disconnected run was proven. No production files or services were touched.

## Scope and environment

- Validation date: 2026-12-20, Windows development host; the latest worker results below supersede earlier measurements in this report.
- Model assets and FLEURS samples are in `D:\vz_tmp\models\ai-teacher-voice`, outside the repository. No model binaries were added to source control.
- The worker was launched as a separate local Uvicorn process, bound to loopback, with the shared bearer-token check. Its health and proxy endpoints were exercised.
- No production host, production data, deployment, migration, service restart, or production file was accessed or changed.
- Audio inputs and transcripts are handled in memory; no test audio or transcript was added to the repository.
- FLEURS validation samples are from [google/fleurs](https://huggingface.co/datasets/google/fleurs), a CC-BY-4.0 dataset. German worker evaluation used six clips; Uzbek candidate evaluation used six clips.

## Acceptance status

| Requirement | Result | Evidence / blocker |
|---|---|---|
| German offline STT | **PASS — limited validation** | Six German FLEURS clips through the worker/proxy; WER 20.80%, CER 8.89%, mean 0.865 s, P95 0.965 s. No learner-accent or dialect certification. |
| German offline TTS | **PASS — synthesis only** | Piper generated a valid 22.05 kHz mono WAV; no human listening or MOS evaluation. |
| Uzbek offline STT | **PASS — limited validation** | Navai Whisper Small Uzbek, CT2 int8, six Uzbek FLEURS clips; WER 18.69%, CER 7.92%, mean 4.543 s, P95 4.917 s. Dialect/noise coverage is not established. |
| Uzbek offline TTS | **PASS — synthesis only** | Gapiring Edge v2 generated a valid 24 kHz mono WAV; no human listening or MOS evaluation. |
| Automatic audio language detection | **PASS — limited validation** | SpeechBrain VoxLingua107 identified 5/6 German and 5/6 Uzbek clips. The remaining one per language was rejected below the 0.8 confidence threshold; no wrong recognizer route occurred in these samples. |
| Manual response-language selection | **PASS — local path only** | German audio with explicitly selected Uzbek answer produced Gapiring TTS. Uzbek audio with a useful German knowledge answer was not completed. |
| Separate worker and authentication | **PASS — local process only** | Separate process, loopback health, internal bearer authentication and backend proxy exercised. The systemd service was not installed or tested. |
| Hard 4 GiB cgroup limit | **NOT PROVEN** | Windows host has no systemd/cgroup `memory.max`; `memory_limit_enforced=false`. |
| 10-user test | **PASS — local requests only** | The latest 1/2/5/10 batches returned 1/1, 2/2, 5/5 and 10/10 successes. Ten-user wall time was 49.83 s, close to the 60 s proxy timeout. Correct nearest-rank P95 was not retained, and this is not a cgroup-limited test. |
| Full offline-network test | **NOT PROVEN** | Local TTS succeeded with `HF_HUB_OFFLINE=1`; the host network itself was not disconnected. |
| Typed chat and VIZU Dialog unchanged | **PASS — change scope** | Neither was edited. This is not a substitute for a full independent regression run. |
| Knowledge CMS and 61 starter entries | **PASS — focused checks** | Existing JSON entries remain; the CMS uses existing settings storage and has focused validation. No migration was added. |

The overall acceptance criteria are **not met**.

## Installed assets, sources, licenses and SHA256

These are local development assets, not production installations.

| Component | Asset / size | License and commercial-use notes | SHA256 |
|---|---|---|---|
| German STT | Vosk `vosk-model-small-de-0.15.zip`, 46,499,967 bytes (44.35 MiB); extracted directory 95,621,761 bytes (91.19 MiB) | Apache-2.0; license in model `COPYING` and [Vosk model list](https://alphacephei.com/vosk/models). | `B7E53C90B1F0A38456F4CD62B366ECD58803CD97CD42B06438E2C131713D5E43` |
| German TTS voice | Piper `de_DE-thorsten-medium.onnx`, 63,221,984 bytes (60.30 MiB); JSON 6,455 bytes | Thorsten voice dataset is CC0 per its [model card](https://huggingface.co/rhasspy/piper-voices/raw/main/de/de_DE/thorsten/medium/MODEL_CARD). Runtime `piper-tts==1.9.0` is GPL-3.0; distribution obligations require review. | ONNX: `FD270EB3D1EBF91D763F8A0F949B1B1BEBDFEFAEA18C3AAF8577DD34536E064F`; JSON: `E5BB7410DCBBCC0BE6F4544F6BC66612B315AB5CB3099EC44BB46D860BC7CCA9` |
| Uzbek TTS | [Gapiring Edge v2](https://huggingface.co/islomov/gapi-uz-gapiring-v2) int8 model bundle, 118,419,216 bytes (112.93 MiB; upstream rounds to 117 MB), 110M parameters; `gapiring==0.2.1` wheel 92,437 bytes | Package/runtime code MIT; model files and voices CC BY 4.0; [upstream states commercial use is included](https://pypi.org/project/gapiring/0.2.1/). Required credit: “Gapiring by Gapi (https://gapi.uz), an adaptation of Kyutai Pocket TTS (https://huggingface.co/kyutai/pocket-tts), CC BY 4.0.” | See per-file hashes below; wheel: `2217B7ED56F9E0AD954932A71766320CD001079D4B1AB3BEF11CDDA49C4F1ED8` |
| Uzbek STT | [Navai Whisper Small Uzbek](https://huggingface.co/navai-uz/whisper-small-uzbek/tree/4b432caf21c2752bca3384b5df1d41cf0da2801d), converted CT2 int8 `model.bin`, 248,203,797 bytes; source `model.safetensors`, 966,995,080 bytes | Apache-2.0 model; commercial use permitted under license and notice obligations. Conversion/runtime uses faster-whisper / CTranslate2. | CT2: `99E30C6DE495B69EA1D9109EDBA240081D60C3875A9D9EE6FFED5EB11BA75D23`; source: `3662E1BAF3A9BC9A3B3DF9BB75060C99708F8C461DF19E0E3ACD80AE6814411E` |
| Audio language ID | [SpeechBrain VoxLingua107 ECAPA](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa), pinned revision `0253049ae131d6a4be1c4f0d8b0ff483a0f8c8e9`; embedding 84,474,355 bytes, classifier 762,555 bytes, normalizer 1,063 bytes | Apache-2.0; commercial use permitted subject to license and attribution/notice requirements. | Embedding: `AB750D5C06D713477045FA798FAB5D33E959DBC0DFE4DE510A9A47844C79A19A`; classifier: `A50D9024FF58D317031C9787D4C6C614D454A87A8EF32F9D36338CD3FF57ADBC`; normalizer: `C369E01DFA2E0D84C6B116F33C7B94F1FE28C061642086538E93CDE3D97C26EF` |

Gapiring Edge model files:

| File | Bytes | SHA256 |
|---|---:|---|
| `bundle.json` | 10,703 | `F11272898D253DDB89BB89504C4A6460E2671EE0CD3B9EF5645FE2C455F2464F` |
| `flow_lm_flow_int8.onnx` | 10,048,804 | `7BAFFD61CF0E6E75995756526749E09C1A751AA6B254CA031C5C677408CC4703` |
| `flow_lm_main_int8.onnx` | 76,290,641 | `A5AF4E0E4A4126B449179737209A38140CE2FB15D2810D98F90162C439DC0D75` |
| `mimi_decoder_int8.onnx` | 22,599,552 | `7008DF92F364372980819258BAE820427FFB7EC6CF8C5B5F61E7BE69E76A2AF6` |
| `text_conditioner_int8.onnx` | 8,274,203 | `0E2B36275200E0EC547DD45638B08B01FAAD01AA8F2D0EC52214F51A76D0EDA1` |
| `tokenizer.json` | 130,097 | `7F210615AB309434B398F8B0323D68215B244ECCA692A81652EA0C67CD1C2B44` |
| `voices/f1.bin` | 266,240 | `194AFC40C3242BA672FDE4913FEF68379DB53EF2AD7A7EC6321F4CAC93FC7668` |
| `voices/f1.npy` | 266,368 | `1C7BF3300CFB3BB68F44BF3CE48E9E25F242EF12297E37FD7995B81B6218C618` |
| `voices/m1.bin` | 266,240 | `D0414C245E37D8A03D8A4A797485AAD28A7B02CB88B915CDBAF42BE923F7B759` |
| `voices/m1.npy` | 266,368 | `CC537C2437AA55C56F1F60BCACFDAA5B99131D64A201362292AA65D0D73D1833` |

SHA256 values above were recalculated locally with `Get-FileHash`. The `tokenizers==0.23.3` pin is required for compatibility with the tested Gapiring package; the installed `tokenizers==1.0.0` had removed an API it uses.

## Rejected STT candidates

The active worker uses Vosk for German and Navai Whisper Small Uzbek for Uzbek. These other Whisper candidates remain disabled. Whisper and faster-whisper upstream code are MIT-licensed ([Whisper](https://github.com/openai/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper)).

| Candidate | Weight file / SHA256 | German FLEURS, n=6 | Uzbek FLEURS, n=6 | Decision |
|---|---|---|---|---|
| [Faster-Whisper multilingual Tiny](https://huggingface.co/Systran/faster-whisper-tiny), int8 | 75,538,270 bytes; `DCB76C6586FC06CBDAC6DD21F14CFD129CC4CDD9DCE19BF4FFA62E59CBE6E6D1` | Auto WER 26.4%, CER 9.24%; mean 0.884 s, P95 0.914 s; RSS 275.2 MiB | Auto language labels varied (`ar`, `pt`, `az`, `fa`); WER 105.61%, CER 81.38%. Forced Uzbek WER 100%, CER 77.13%. | Not selected. |
| [Faster-Whisper multilingual Base](https://huggingface.co/Systran/faster-whisper-base), int8 | 145,217,532 bytes; `D01C3014881C9C6F3133C182F3D2887EB6CA1C789A7538C5C007196857A0A6A9` | Auto WER 12.8%, CER 4.69%; mean 1.420 s, P95 1.447 s; RSS 427.8 MiB | Auto language labels varied (`kk`, `ar`, `pt`, `fa`, `ps`); WER 100%, CER 98.68%. Forced Uzbek WER 98.13%, CER 68.77%. | Not selected; Uzbek fails. |
| [`mirodil/whisper-tiny-uzbek`](https://huggingface.co/mirodil/whisper-tiny-uzbek/tree/52ce38d1340adbd9d05c8d8b691e3a6fd3449ee1), revision `52ce38d1340adbd9d05c8d8b691e3a6fd3449ee1` | `model.safetensors`, 151,061,672 bytes; `32770CD750470731CAAC857E7F1EF4B4733716940BDA6164C8C33766D0C4B987` | Not tested for German. | WER 75.7%, CER 22.43%; mean 1.042 s, P95 1.101 s; peak RSS 534.8 MiB. | Apache-2.0 model card; quality inadequate, not enabled. |

[TinyASR](https://github.com/dkaraush/tinyasr)'s upstream Uzbek scores were not independently reproduced. It was not adopted because it is GPL-3.0-or-later and its distribution terms need an explicit decision. Published project scores are not VIZU test results.

## Real audio and TTS results

| Test | Result |
|---|---|
| Six German FLEURS audio clips through the real worker/proxy | WER 20.80%, CER 8.89%, mean latency 0.865 s, P95 0.965 s. |
| Six Uzbek FLEURS clips through Uzbek STT worker | WER 18.69%, CER 7.92%, mean latency 4.543 s, P95 4.917 s. |
| German/Uzbek language ID, FLEURS | 5/6 clips correctly identified per language; the remaining clip per language abstained at the 0.8 threshold. |
| German synthetic Piper speech -> Vosk transcript -> local knowledge answer `cases-dativ-akkusativ` -> German Piper audio | Completed successfully. This was a real model-generated audio round trip, not a held-out human-quality assessment. |
| German FLEURS speech -> transcript -> explicitly selected Uzbek answer -> Gapiring Uzbek audio | Completed successfully. This tests explicit output-language selection, not Uzbek speech recognition. |
| Uzbek FLEURS audio -> transcript | Uzbek transcription passed on six clips; the complete useful answer/audio path was not proven. |
| Uzbek model-generated speech -> transcript -> knowledge answer | **Not completed successfully**: ASR omitted key German grammar terms, retrieval found no verified topic, and the engine correctly returned its clarification fallback. This blocks a useful Uzbek round-trip claim. |
| Uzbek audio -> explicitly selected German answer -> TTS | **NOT TESTED end to end**. |
| Noisy German audio, one sample at 15 dB SNR | WER 64.29%; noise robustness is inadequate/unvalidated. |
| Long and empty input | A 26.42-second clip was accepted; empty audio returned 422. The configured cap is 30 seconds. |
| Mixed-language speech | Not tested. |
| German TTS sample, Piper | First call 0.788 s; mean of 3 warm calls 0.142 s. Output: mono 22.05 kHz, 16-bit PCM WAV, 2.276 s, 100,396 bytes. |
| Uzbek TTS sample, Gapiring | First call 1.140 s; mean of 3 warm calls 0.647 s. Output: mono 24 kHz, 16-bit PCM WAV, 3.440 s, 165,164 bytes. |

TTS `PASS` means a local WAV was synthesized and its format checked. No human listening panel, MOS, dialect assessment, or objective perceptual-quality score was run.

## Worker resource and concurrency measurements

The process monitor was corrected to follow Uvicorn's actual inference child (the supervisor process is only a few MiB). A monitor sampled that child from before model loading through warm-up and the stress batches.

- Peak local worker process-tree RSS during the latest stress run: **1,875.7 MiB**. This is observed usage, not enforcement.
- Aggregate worker-tree CPU time for the 12 manual STT requests: **56.03 CPU seconds**; stress-run CPU time: **171.89 CPU seconds**. These are aggregate process CPU times, not percentages.
- Worker health after the load test: HTTP 200.
- `memory_limit_enforced`: **false**; cgroup current/max metrics were unavailable.
- The application has a 3 GiB admission guard, one active inference plus at most nine queued requests, and a 45-second queue wait. This is not a kernel-enforced 4 GiB cap.
- `deploy/systemd/vizu-voice.service` requests `MemoryHigh=3G` and `MemoryMax=4G`; it was not installed. No `memory.max` could be read on this host.

| Concurrent callers | Success | 503 busy | Mean response latency | P95 response latency |
|---:|---:|---:|---:|---:|
| 1 | 1/1 | 0 | 5.115 s | Not retained |
| 2 | 2/2 | 0 | 7.487 s | Not retained |
| 5 | 5/5 | 0 | 15.047 s | Not retained |
| 10 | 10/10 | 0 | 27.231 s | Not retained |

The earlier stress report used an invalid floor-index P95 calculation. Raw per-request latencies are not available to recompute nearest-rank P95, so P95 is deliberately not reported. The 10-user batch took 49.83 s wall time; no worker crash was observed.

## Offline, privacy, and regression evidence

- Gapiring synthesis completed with `HF_HUB_OFFLINE=1` and local model files. Vosk/Piper are also local assets. A host-wide network-disconnection test was not performed, so offline operation is not fully proven.
- The voice path has no cloud fallback; unavailable STT fails explicitly. Uzbek inference runs in a child process with a timeout and minimal environment. Voice inputs are bounded and transient. Existing authentication and rate limits remain in the voice routes.
- Typed AI Teacher chat and VIZU Dialog source paths were not changed. Latest focused voice and page-registration tests: **37 passed, 2 warnings, 3 subtests**. No full backend suite or complete typed-chat/VIZU Dialog end-to-end regression suite was run.
- Frontend type-check, changed-file ESLint and 204 frontend unit tests passed earlier in this task; those checks were not rerun for the documentation-only updates.
- The admin CMS preserves all 61 JSON starter entries and uses the existing settings storage; no migration is needed or was run.

## Remaining blockers

1. Improve Uzbek speech-to-knowledge matching without returning a wrong topic; verify Uzbek Latin, accents/dialects and noisy input on a larger independently annotated set.
2. Verify Gapiring and Piper output quality with Uzbek/German listeners, including pronunciation and naturalness.
3. Run true network-disconnected tests for model loading, STT, knowledge answers and TTS.
4. On isolated Linux staging, install the worker service and verify actual cgroup `memory.high` and `memory.max`; repeat stress there before setting `memory_limit_enforced=true`.
5. Re-run the 1/2/5/10 test with retained per-request timings and nearest-rank P95 under the verified hard limit.
6. Run full backend, frontend and browser end-to-end regression suites before considering release.

Until these blockers are cleared, this feature is **not production-ready**.
