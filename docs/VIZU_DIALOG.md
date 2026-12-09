# VIZU Dialog — AI voice conversations with VIZU-Bot (A1 first)

Status 2026-12-09: **DEPLOYED to production as overlay 89** (owner: "kalit kiritib keyin deploy qil"), **NOT pushed to GitHub.** Migration `c4f2a8d6e913` applied, 5 A1 topics seeded and published, `GEMINI_API_KEY` replaced by the owner's new key. Verified live on the server: Gemini TTS -> WAV -> Gemini STT round trip (a short sentence, nothing stored). **Not yet tested with a real student, a phone or Azure**; STT of real learner speech and the pronunciation thresholds still need tuning.
Nothing in this feature has been tried against a real TTS / STT / pronunciation provider (no keys, no paid calls were made); see "Limitations".

## What a student does

`/dialog` (sidebar "VIZU Dialog") → pick a topic → `/dialog/<slug>`: animated scene (VIZU-Bot left, the student's avatar right) → microphone explanation + "Mikrofon erlauben und starten"
→ VIZU-Bot speaks (server voice, browser voice as fallback) → **when the audio has ended the microphone starts by itself** (only if the permission was granted and the student did not switch to typing)
→ the answer ends by itself after a pause (voice-activity detection) or with "Fertig – senden" → upload → the **server** evaluates → ACCEPT (praise, next turn) or RETRY
(VIZU-Bot says "Bitte wiederhole den Satz." + the correct sentence, the microphone starts again) → after the last turn the server completes the session and returns the report.

Five A1 dialogues (German + Uzbek in Latin script, 17-21 turns each, 9-10 student turns, personalised answers): `sich-vorstellen`, `im-cafe`, `im-supermarkt`, `unterwegs-in-der-stadt`, `mein-tagesablauf`
(`backend/app/services/dialog/content/*.py`). Student turns are `repeat` (say the shown sentence) or `answer` (free answer matched against templates with `{slot}` / `{*}`; slots such as the name are remembered and used in later bot lines).

## Rules the server enforces (the client cannot change them)

- Outcomes `ACCEPT | RETRY_PRONUNCIATION | RETRY_ANSWER | RETRY_AUDIO | ASSISTED` come from `services/dialog/evaluate.py`; position, retries, completion and score are decided in `engine.py`. A request carries no score / outcome / completed flag (`extra="forbid"`).
- Score per turn: first try 100, -15 per failed attempt (min 55), assisted 25, typed answer capped at 70. After `max_retries` failures VIZU-Bot gives the sentence and moves on (ASSISTED). Unclear audio (`RETRY_AUDIO`) is not counted as a retry (cap `max_retries + 2`).
- Idempotency: unique `(session_id, request_id)`; the stored result is returned again (client repeats a failed upload with the same id). One active session per user and topic (partial unique index). Row lock when a turn is finished.
- Limits: per-user request buckets (`config.THROTTLE`), `daily_attempt_limit`, audio 800 B - 3 MB and ≤ 30 s, text ≤ 300 chars. The recording is checked by magic bytes + declared MIME, decoded from a temp file that is deleted; **no raw audio is stored**.
- The optional Gemini "tutor" judges only an answer that matched no template; its JSON is validated and it cannot skip turns, change retries or complete a session.
- Students only ever read their own session (other ids are 404). The bot only speaks text the server chose (script turn, `target-N`, fixed phrase); the client never sends text to be synthesised.

## Pronunciation: what is real and what is not

- Real phoneme / word scores exist **only** with the Azure Pronunciation Assessment provider (`DIALOG_PRONUNCIATION_PROVIDER=azure`). Their values are stored as `source=provider`.
- Without it the "pronunciation" layer is a **text comparison** of what the speech recogniser heard against the target: word alignment (ok / close / wrong / missing / extra), word accuracy, completeness, word order, heuristic sound hints
  (sch, ch, ü, ö, ä, r, endings, vowel length) labelled `source: text_comparison`. The UI and the report say so ("Eine Laut-für-Laut-Prüfung ist nicht aktiviert"). STT confidence is only used to ask "speak again", never as a pronunciation score.
- Gemini speech-to-text returns only qualitative observations, not scores.

## Providers and credentials (names only — set them in the server environment, never in the frontend or the repo)

| Purpose | Provider (adapter) | Settings / env names | Notes |
|---|---|---|---|
| Text-to-Speech | Gemini TTS (default) | `GEMINI_API_KEY`, `DIALOG_GEMINI_TTS_MODEL` | PCM wrapped to WAV; cheap, German voices, slow speed prompt |
| | OpenAI `/audio/speech` | `OPENAI_API_KEY`, `DIALOG_OPENAI_TTS_MODEL` | good German, paid |
| | Google Cloud TTS | `GOOGLE_TTS_API_KEY` | Neural2 voices (`de-DE-Neural2-G/H`); key sent in the `X-Goog-Api-Key` header |
| | Browser speechSynthesis | – | automatic fallback; quality depends on the device |
| Speech-to-Text | existing `SpeechToTextService` (gemini / openai / groq with Groq fallback) | `DIALOG_STT_PROVIDER`, `SPEECH_TO_TEXT_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY` | Groq / OpenAI Whisper are the most literal (best for "did he say the sentence") |
| Pronunciation | none (text comparison) / Azure | `DIALOG_PRONUNCIATION_PROVIDER` (`none` / `azure`), `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` | only Azure gives phoneme scores |
| Free-answer tutor | Gemini | `GEMINI_API_KEY` | optional |

Provider choice and all thresholds can be changed by a Super Admin at `/admin/dialog` → "Schwellen & Limits" (stored in `dialog_settings`, validated; `''` = the server default from the env). TTS audio is cached on disk
(`app/protected_storage/dialog-tts`, key = sha256 of text + voice + speed) so each sentence is synthesised once for all students. Fallback chain for TTS: selected provider → other configured providers → browser voice.

Thresholds (`dialog_settings`, per topic in `dialog_topics.pron_config`, per turn in `dialog_turns.pron`): `accept_accuracy` 75 %, `min_pronunciation` 60 (provider only), `min_confidence` 30 %, `max_retries` 3, `daily_attempt_limit` 400.

## Admin (`/admin/dialog`, German UI)

Topics + script editor (turn kinds, German / Uzbek text, accepted answer templates, hints, next position; server validation: Latin-script Uzbek, template syntax, slots), publish / unpublish (publish is refused with the reason, e.g. `HINT_MISSING_AT_8`),
level A1-C1 per topic (only the five A1 topics are seeded; everything else is an unpublished draft), providers status, thresholds, anonymised statistics (started / completed / abandoned, average score and retries, hardest turns, common sound issues — no names, texts or audio).
Read = `require_admin_panel_access`, content = `require_content_editor`, settings = `require_super_admin`; every change is audited (`dialog_*` actions).

## Local setup

```powershell
# backend (see .claude/rules/testing.md for the local PostgreSQL cluster on :54329)
cd backend; python -m alembic upgrade head
python -m app.scripts.dialog_seed plan                      # read-only
python -m app.scripts.dialog_seed apply --confirm <plan id> # create-only; add --draft to keep the topics unpublished
# optional, for real voices (names only; values go into backend/.env, never into the chat or the repo)
#   GEMINI_API_KEY / OPENAI_API_KEY / GROQ_API_KEY / GOOGLE_TTS_API_KEY / AZURE_SPEECH_KEY + AZURE_SPEECH_REGION
#   DIALOG_TTS_PROVIDER=gemini|openai|google|browser  DIALOG_STT_PROVIDER=gemini|openai|groq  DIALOG_PRONUNCIATION_PROVIDER=none|azure
# frontend: http://localhost:3000/dialog (microphone needs https or localhost)
```

## Tests (all with mocked providers, no paid calls)

- Backend: `tests/test_dialog_core.py` (content integrity of the five dialogues, template matching, pronunciation comparison, decisions, tutor validation, audio checks, provider adapters mocked, settings / throttle / TTS key),
  `tests/test_dialog_engine.py` (DB: full playthrough of every topic, progress, retries / assisted, unclear audio, STT failure, bad uploads, idempotent replay, recovery after restart, typed fallback, limits, IDOR, TTS cache + fallback,
  Azure scores, admin validation / history / stats / settings, 401 / 403 and an HTTP round trip), `tests/test_dialog_migration.py` (up → down → up, additive).
- Frontend unit: `tests/unit/dialog-flow.test.mjs` (flow decisions, auto-mic rule, VAD, WAV encoder / resampler).
- E2E `e2e/tests/dialog.spec.ts` (desktop + Pixel 7): real Chrome with a **fake microphone**, dialog API mocked in the test — auto-listening after the bot audio, WAV upload, retry sentence + mic again, accept, completion report, Escape / Space,
  same request id after a failed upload, microphone denied (explanation, recovery, typed fallback), no horizontal scroll; real backend with typed answers through all of `sich-vorstellen`; 401 / 403; admin page.

## Offline recognition (Vosk, overlay 92, 2026-12-09)

Owner request: recognise and judge speech with no AI service. `DIALOG_STT_PROVIDER=vosk` (or the admin setting `stt_provider = vosk`) runs the Kaldi model `vosk-model-small-de-0.15` (Apache-2.0, 46 MB zip, ~92 MB on disk) inside the backend: no key, no cost, nothing leaves the server, no cloud fallback (if the model is missing the answer is `STT_UNAVAILABLE`, nothing is stored). `DIALOG_TUTOR_ENABLED=false` switches the optional Gemini answer judge off, so the decision is only `evaluate.py` / `pronunciation.py` (word comparison, default `accept_accuracy` 75, sentences under 8 words must match exactly). The bot's voice (TTS) is still Gemini + the disk cache.

- Code: `services/dialog/vosk_stt.py` (lazy model singleton per worker, 16 kHz mono WAV used directly, other formats through ffmpeg), `providers.transcribe`, settings `DIALOG_VOSK_MODEL_PATH` (default `/opt/vizu/models/vosk-model-small-de-0.15`), `DIALOG_TUTOR_ENABLED`. Server: `vosk==0.3.45` + deps in `requirements.txt`, model in `/opt/vizu/models/` (zip sha256 `b7e53c90…5e43`), `.env` has `DIALOG_STT_PROVIDER=vosk`, `DIALOG_TUTOR_ENABLED=false`. Rollback: set both back (or empty) in `.env` + restart; the admin setting can also be changed live.
- Measure it yourself (read-only): `python -m app.scripts.dialog_stt_eval --manifest M.tsv --audio-dir DIR [--limit N] [--show-misses N] [--out report.json]` (TSV: file, spoken text). It uses the same word normalisation and the same acceptance rule as the live Dialog.

Measured 2026-12-09 (identical numbers locally and on the production server; seed 1; the recordings are external test data, never stored in the repo):

| Test set | Recordings | Word accuracy | Exact sentence | Dialog accepts at once | Wrong sentence accepted | Decode time (server) |
|---|---|---|---|---|---|---|
| Tatoeba short sentences (2-8 words, 12 native volunteers, mp3) | 167 | 91.5 % | 73.1 % | 83.2 % | 0 % | 0.7 s per 2 s clip |
| FLEURS de_de read news sentences (long, ~13 s, hard vocabulary) | 120 | 79.2 % | 9.2 % | 93.3 % | 0 % | 2.1 s per 13 s clip |

"Word accuracy" = 1 - word error rate. "Accepts at once" = outcome ACCEPT for the correct sentence with the default thresholds (the rest got RETRY_PRONUNCIATION and may retry). "Wrong sentence accepted" = each recording judged against a different sentence. Typical misses are real recognition errors on short words and names ("Tom ist berühmt" -> "tom ist beruhigend") and spelling variants (`zuhause` / `zu hause`). **These numbers describe only those recordings (native adults, decent microphones). Real learner speech (Uzbek accent, phone microphones, noise) is not measured and will score lower: measure it on real, consented recordings before promising a percentage to students.**
## Offline bot voice (Piper, overlay 93, 2026-12-09)

Problem found in production the same day: the bot voice came from Gemini TTS on a free-tier key, which answered HTTP 429 / timeouts (9 of 19 audio requests 503, only 4 lines cached), so topics 2-5 had no sound and the microphone only appeared after each failing line had waited up to 40 s. Fix: provider `piper` (`services/dialog/local_tts.py`, Piper voice `de_DE-thorsten-medium`, CC0 voice data; `piper-tts` 1.9.0 is GPL-3.0 and only runs on the server, nothing is distributed). `DIALOG_TTS_PROVIDER=piper` makes it first in the chain (Gemini stays as the fallback; with another provider chosen piper is the last resort). Voice files: `/opt/vizu/models/piper/` (onnx sha256 `fd270eb3…064f`, 63 MB), setting `DIALOG_PIPER_MODEL_DIR`. A sentence takes ~0.15-1 s on the server (first call after a restart ~1 s per worker), results are cached on disk like before; the old Gemini-voice cache files were moved to the backup dir so one topic never mixes two voices. Round trip check: Piper audio transcribed by Vosk returned the same sentences. The voice is male (Thorsten), the old one was female (Kore). Rollback: `DIALOG_TTS_PROVIDER=gemini` in `.env` (or the admin setting `tts_provider`) + restart.

Client: while the bot is speaking a button "Weiter zum Mikrofon / Mikrofonga o'tish" (`dialog-skip-speech`) goes straight to answering; the audio wait is 15 s instead of 40 s.
## Small flaws accepted + 10 VC per dialog (overlay 94, 2026-12-09)

- **Leniency:** admin setting `allowed_errors` (default 1, 0-3, also per topic / turn via `pron_config`): a repeated sentence of 3+ words with up to that many wrong / missing words (and word accuracy >= 50 %) is ACCEPTED with the hint "Das ist richtig! Fast perfekt." (`evaluate.judge_repeat`); an answer turn that fails its templates gets a second chance with ONE literal word of a template missing or replaced by one other word (`answers.match_lenient`, only templates with 3+ literal words, so a slot such as the name can never swallow a different answer). Two-word sentences, wrong word order, silence and 2+ errors stay retries. `0` = the old strict behaviour. Effect on the measured set (Tatoeba, 167 short sentences) is not re-measured: it can only raise the accepted share above the 83.2 % of overlay 92.
- **Reward:** coin rule `dialog_completed` = 10 VC (migration `d9a3f6b1c8e2`, ACTIVE, not part of the 14 official rules, managed in Admin -> VIZU Economy -> Belohnungen). `engine._complete` -> `coin.hooks.dialog_completed` (savepoint: a failing reward never breaks the dialogue); event reference `dialog:<topic id>` = once per student and topic, repeating a topic pays nothing; typed answers count too (a completion is a completion). The result carries `reward_vc` and the report shows "+10 VC". No backfill for dialogues finished before the deploy. 10 VC = 1000 UZS at the display rate: to change the amount edit the rule; to pay every completion the event reference would have to include the session id (then add a daily limit to the rule).
## Limitations (do not claim more than this)

- Live-verified on 2026-12-09 (local + the production server, new Gemini key): Gemini TTS (`gemini-2.5-flash-preview-tts`, voice Kore, the German style prefix is NOT spoken) -> 24 kHz WAV -> Gemini STT returned the exact sentence. **Not live-verified:** OpenAI / Google TTS, Groq / OpenAI STT for dialogs, Azure, real learner speech, phones. Costs in this file are list prices from memory.
- Pronunciation scoring is text-comparison based unless Azure is configured. Even with Azure the thresholds are defaults and need tuning on real learner audio.
- The browser fake microphone produces beeps, not speech: the E2E proves recording / encoding / upload / flow, not speech recognition.
- Characters and scenes are built-in SVG + CSS (no upload manager for custom characters / backgrounds; the scene key chooses one of five).
- Not tested on a physical phone or iOS Safari (AudioWorklet / speechSynthesis differences); the Android app already declares `RECORD_AUDIO`, but whether the Capacitor WebView grants `getUserMedia` to the site was not tested.
- Only A1 content exists; A2-C1 are supported by the data model and the admin editor but have no scripts.
- Session recovery is server-side (resume restarts the pending bot lines of the current turn); an interrupted recording is discarded.

## Pre-production validation (2026-12-09, done locally before the deploy; the live results are in the "Live check" section at the end)

### Provider compatibility matrix

"Docs" = checked against the provider's current public documentation on 2026-12-09. "Live" = a real, authorised call was made: **none yet** for any provider.

| Provider | Adapter | Auth (server side only) | Request / response | Docs | Live | Known gap / risk |
|---|---|---|---|---|---|---|
| Gemini TTS | `_gemini_tts` | `x-goog-api-key` header (was `?key=` in the URL: fixed) | `models/{model}:generateContent`, `responseModalities: [AUDIO]`, voice `Kore/Puck/Charon/Aoede/Zephyr`; answer = base64 PCM `audio/L16;rate=24000`, wrapped to WAV | yes (2.5 TTS models) | no | Gemini 3.x TTS uses another API (Interactions) and treats the text more literally: the adapter **refuses** any model that does not start with `gemini-2.5` (no call is made) and the chain falls back. German style prefix may be spoken aloud by some models: check by ear. Model is a preview model: names can change |
| OpenAI TTS | `_openai_tts` | `Authorization: Bearer` | `POST /v1/audio/speech`, mp3, `speed` for `tts-1*`, `instructions` for `gpt-4o-mini-tts` | yes | no | OpenAI announced deprecation dates for older TTS / STT models (TTS 2027-01-06, STT 2027-02-26): re-check the model names before then |
| Google Cloud TTS | `_google_tts` | `X-Goog-Api-Key` header (was `?key=`: fixed) | `POST /v1/text:synthesize`, MP3, `speakingRate` 0.85, voice `de-DE-Neural2-G/H` (the old default `-F` / `-B` is not a documented de-DE Neural2 voice: replaced) | partly | no | Whether API-key auth is accepted for the project's key restrictions is **unverified** (some Google APIs need OAuth); `speakingRate` range 0.25-2.0 documented |
| STT (existing `SpeechToTextService`) | `transcribe` | per provider | WAV 16 kHz mono, language `de`; Whisper `verbose_json` gives `avg_logprob` -> confidence; Gemini gives qualitative observations | yes (existing service, used by Sprechen) | no for dialogs | `whisper-1` default; Groq `whisper-large-v3-turbo` fallback; short 2-4 s answers are the weak spot: check hallucinated text on silence |
| Azure Pronunciation Assessment | `azure_assess` | `Ocp-Apim-Subscription-Key`, regional host | short-audio REST, `Pronunciation-Assessment` header (base64 JSON), `ReferenceText` is **required** -> only the "repeat the sentence" turns are assessed; free answers use the STT-based judgement | partly | no | de-DE phoneme level and prosody (documented for en-US only) **unverified**: the adapter reads whatever is returned and treats a missing value as "not available"; both the nested and the flat word format are parsed |

Adapter changes of this validation: key out of URLs (access logs), voice whitelists per provider (an OpenAI voice name no longer reaches Gemini and vice versa), Gemini model guard, Azure never called without a reference text, flat / nested Azure parsing.
A provider failure is always `ProviderError("HTTP <code>")` or a type name: never the URL, header or key (test `test_http_errors_never_carry_the_key`).

### Mocked tests vs. real tests

- **Mocked (automated, in the suite):** request URL / header / body shape, voice whitelist, model guard, response parsing (PCM -> WAV, MP3, base64, nested + flat Azure), unreadable / empty answers, fallback chain, no key in errors or logs (`tests/test_dialog_core.py::TestProviders`, `test_dialog_engine.py`). `http_post` is the single mock point; nothing in the suite can make a paid call.
- **Real (manual, never run yet):** the procedure below. Until it is done, "provider X works" must not be claimed.

### Manual live-test procedure (owner / authorised person, local machine, a throw-away key with a low spend cap)

1. Put the key in `backend/.env` (names only: `GEMINI_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`, `GOOGLE_TTS_API_KEY`, `AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION`; `DIALOG_TTS_PROVIDER`, `DIALOG_STT_PROVIDER`, `DIALOG_PRONUNCIATION_PROVIDER`). Never paste the value into a chat, a log or the repo. Use the local DB only.
2. Start the local stack, seed the topics (`dialog_seed plan` -> `apply --confirm`), log in as a local test student.
3. TTS: open `/dialog/sich-vorstellen`. Listen to every bot line: German pronunciation, no spoken style prefix ("Sprich klar..."), no cut-off, speed `slow`. Repeat with `DIALOG_TTS_PROVIDER` = each provider. The files land in `app/protected_storage/dialog-tts` (delete it between providers: the cache key does not contain the provider).
4. STT: answer each turn with correct, wrong and half-correct German (also a whispered answer and 3 s of silence): check the heard text in the report, that silence is `RETRY_AUDIO` (no invented sentence) and the confidence values.
5. Azure (optional): set `DIALOG_PRONUNCIATION_PROVIDER=azure`, repeat the target sentences correctly and with typical Uzbek-speaker errors (ch-sound, "r", umlauts, final devoicing): check the stored accuracy / fluency / completeness, whether `prosody` and phonemes are present for de-DE, and tune `accept_accuracy` / `min_pronunciation` from the results.
6. Errors: temporarily use a wrong key -> the dialog must still run with the browser voice and typed answers; no key in the server log (`grep` for the first 6 characters of the key in `journalctl` / the log file).
7. Write the real outcome of every step into this file (date, provider, model, result). Delete the throw-away key afterwards.

### Indicative cost per completed dialogue

Counted from the scripts: a dialogue has 17-21 turns; VIZU-Bot lines are 460-650 characters per dialogue (avg 550), target sentences to repeat 85-200 (avg 140), model answers 100-200 (spoken only after failed attempts). Spoken speech rate about 15 characters / second, so one dialogue is about 45-55 s of bot audio. A student makes about 14 attempts of about 4 s = about 1 minute of recorded audio.
**The static lines are synthesised once and cached for everybody**, so the TTS cost is paid by the first student of each topic (plus personalised lines such as the student's name, 184 characters in `sich-vorstellen`); afterwards it is about zero. Prices below are public list prices as remembered on 2026-12-09 and were **not re-verified against the price pages in this session**: check them before budgeting.

| Part | Provider | Basis | Per dialogue |
|---|---|---|---|
| TTS, cold cache (about 700 characters / 50 s) | OpenAI `gpt-4o-mini-tts` | about USD 0.015 / minute of audio | about USD 0.012 |
| | OpenAI `tts-1` | USD 15 / 1 M characters | about USD 0.011 |
| | Google Neural2 | USD 16 / 1 M characters (first 1 M / month free) | about USD 0.011 |
| | Gemini 2.5 Flash TTS | audio output about 25 tokens / s, USD 10 / 1 M tokens | about USD 0.013 |
| TTS, warm cache | any | only personalised lines | below USD 0.003 |
| STT (about 1 min) | Groq `whisper-large-v3-turbo` | about USD 0.04 / hour | about USD 0.001 |
| | OpenAI `gpt-4o-mini-transcribe` / `whisper-1` | USD 0.003 / 0.006 per minute | USD 0.003 / 0.006 |
| | Gemini Flash (audio input) | about 32 tokens / s | about USD 0.002 |
| Pronunciation (about 0.5 min of repeat turns) | Azure | per audio hour, pronunciation assessment may be billed on top of speech-to-text | about USD 0.01-0.03 |

Worst case (cold cache, OpenAI STT, Azure) is about USD 0.03; the normal case (warm cache, Groq / Gemini STT, no Azure) is below USD 0.005 per completed dialogue. The daily limit (`daily_attempt_limit` 400 attempts / user) bounds abuse: 400 x 4 s is about 27 min of audio per user per day (about USD 0.16 with whisper-1).

### Mobile and microphone (analysis only, no APK change, no device test)

- **Android shell** (`mobile/`, Capacitor 8 loading `https://vizu-deutsch.com`): the manifest declares `RECORD_AUDIO` and `MODIFY_AUDIO_SETTINGS`; `MainActivity` is the plain `BridgeActivity` and relies on Capacitor's own WebChromeClient to answer the WebView's `onPermissionRequest` for `getUserMedia`. That Capacitor code could not be inspected here (`node_modules` is off-limits), so "the WebView grants the microphone to the live site, and Android asks for the runtime permission on first use" is **unverified until tested on a device**. The existing Sprechen (speaking) exercise uses the same `getUserMedia` path: if it records in the installed app, VIZU Dialog will too. If it does not, a native permission bridge would be an APK change and needs the owner's explicit request.
- **iOS** is a PWA / Safari: `getUserMedia` needs a user gesture on first use and https; the first prompt cannot be reopened from JavaScript (the student must use Settings -> Safari -> Microphone). `AudioContext` starts suspended until a gesture: the recorder calls `resume()`; the Start button of the room is the gesture that also unlocks `<audio>` playback and `speechSynthesis`. AudioWorklet is used with a ScriptProcessor fallback. iOS plays the server voice as WAV / MP3 (no WebM / Opus is produced anywhere).
- **Recovery already implemented:** permission denied / no device -> explanation + "try again" + typed-answer fallback (`mic_denied`, `mic_unsupported`); permission revoked while open (Permissions API `onchange`); track ended (headset unplugged, another app takes the mic) -> the answer is finished with an error and can be re-recorded; page hidden (`visibilitychange`) -> recording stopped and discarded; bot audio blocked by autoplay -> the student presses play, no dead end; request id kept after a failed upload so a retry cannot double-count.
- **Known small gap:** `NotReadableError` (microphone in use by another app / call) is shown as "denied" (the text tells the student to allow the microphone); the retry button still works once the other app lets go. A separate "busy" message would be a later polish.
- **Real-device checklist (Android installed app, Android Chrome, iPhone Safari / PWA):**
  1. First start: permission prompt appears once, Allow -> bot speaks -> the microphone opens by itself (Android) / after the tap (iOS).
  2. Deny -> the explanation shows; typed answer works; after enabling in system settings and returning, "try again" works without reloading.
  3. Lock the screen / switch app during recording -> returns to a clean state, no stuck "listening", answer can be repeated.
  4. Incoming call or other app using the mic -> error state, recovery after the call.
  5. Bluetooth headset connected / disconnected during the dialogue -> recording stops cleanly; the next one uses the current device.
  6. Volume / silent switch (iPhone): the bot voice is audible with the ringer on; with the ringer off, say what happens (document it).
  7. Poor network: upload retry keeps the same request id; the answer is counted once.
  8. Rotate the phone and open the keyboard: the room has no horizontal scroll, the mic button stays reachable.
  9. 10-minute run on a mid-range phone: no stutter of the character animation, no heat.

### Characters and scenes

Existing moods (idle float + blink, speaking mouth / nod / sound waves, listening tilt + rings, thinking dots, correct / happy hop + stars + waving arm, completed spin stars, incorrect shake + brow) were kept. Added: a slow "pondering" head sway while thinking, a gentle encouraging tilt after the retry shake (the bot looks like it is inviting a second try instead of stopping), and on phones (<= 640 px) the long decorative scene loops (bus, sun path, clock hands, clouds, cart) are switched off to save CPU / battery. Transform / opacity only; `prefers-reduced-motion` still switches everything off; the dialogue logic and `data-mood` contract are untouched. Verified only by CSS review and the existing unit / API tests: the Playwright run was not repeated after this CSS-only change.

### Security review (backend)

- Auth: every route needs a login (`get_current_user`; test `test_every_route_needs_a_login`), admin read = `require_admin_panel_access`, content = `require_content_editor`, settings = `require_super_admin`; 401 / 403 tests exist.
- Ownership: sessions, attempts, audio and reports are looked up by `(session id, user id)`; another student's id gives 404 (IDOR tests in `test_dialog_engine.py`). TTS audio is only served through the session-checked endpoint, `Cache-Control` private, storage paths never returned.
- Idempotency: unique `(session_id, request_id)`; a replay returns the stored result, the same id with another position is `409 REQUEST_ID_REUSED`; the session row is locked while the result is written (two parallel requests of one student are serialised).
- Limits: per-user, per-bucket throttles (`TOO_MANY_REQUESTS`) and `daily_attempt_limit`. The throttle store is in process memory: with 3 uvicorn workers (production) a user's effective limit is up to 3x the configured one; the daily limit is DB-based and exact. Acceptable now, move the throttle to the DB / Redis if abuse appears.
- Audio retention: the upload is checked (extension, declared MIME, content sniff, size / duration) and held in memory / a temp file that is deleted in `finally`; **no recording is ever stored**; only text, scores and phoneme labels are saved.
- Secrets: all provider keys come from `settings`, are sent only in request headers server-side, never returned by the API (the admin status shows booleans), never in an exception message or log line (tests with sentinel keys).
- Open: provider calls are synchronous (`urllib`) inside request handlers: a slow provider ties up a worker for up to 30-60 s (TTS) - keep the pool size in mind when switching on real providers; the cache lock means a thundering herd on a new line costs one call.

### Migration `c4f2a8d6e913` (VIZU Dialog) - rollback safety

Additive: seven new tables, no existing table / column / data touched, `down_revision a3d8f5b2c7e1` (one head). Foreign keys: `dialog_*` -> `users` with `ON DELETE CASCADE` (a deleted user removes their dialog history, consistent with the other learner tables) and `dialog_settings.updated_by` `SET NULL`. Downgrade drops the seven tables in dependency order: **all dialog history is lost**, nothing else changes, and the old code (before this module) does not reference the tables, so the schema can stay in place when the code is rolled back (recommended: roll back code, leave the tables). Upgrade -> downgrade -> upgrade is tested (`test_dialog_migration.py`). Production procedure when the owner approves a release: backup + restore check, `alembic upgrade a3d8f5b2c7e1:c4f2a8d6e913 --sql` review, upgrade, `dialog_seed plan` -> `apply --confirm` (topics created; use `--draft` to keep them unpublished), smoke test. Never an automatic downgrade.

### Overlay-87 data scripts (read-only analysis, NOT executed, NOT modified)

Both are deployed as code (overlay 87) but have not been applied on production; plan ids recorded on 2026-12-09: `53a082491f45` (`goethe_a1_scale_100`) and `491410438abe` (`vizu_multilevel_level_bands`). Plan ids are a hash of the changes, so they change when new attempts finish: always run `plan` again and use the id it prints.

| | `goethe_a1_scale_100` | `vizu_multilevel_level_bands` |
|---|---|---|
| Table / rows | `mock_test_attempts` of every finished Goethe A1 attempt (not in-progress / cancelled) | `vizu_multilevel_attempts` with status completed, final result, not `NO_CONTENT` |
| Columns changed | `total_score`, `max_score` (60 -> 100), `result_level`, `status` (if a part is missing) | `overall_level`, `discarded_reason` (BELOW_A1 <-> none) |
| Depends on | `goethe_a1.total / grade / section_passed`, `multilevel_exam_service._sections / _recompute_goethe` (code of overlay 87 live) | `service.level_for_total / build_result / is_result_final` (code of overlay 87 live) |
| Untouched | raw part scores, answers, texts, recordings, AI results, overrides | scores, answers, texts, recordings, certificate numbers, anonymous below-A1 tally |
| Safety | `plan` is read-only (rolled back), prints counts only; `apply --confirm <plan id> --backup-dir` re-checks the plan, writes a JSON backup of the touched rows, one audit entry; idempotent (second plan = 0) | same |

Impact: students see different totals / levels for attempts already finished (e.g. a Goethe A1 "36 / 60" becomes a 100-point total with the 15-point section rule; a VIZU-Multilevel result may move up or down a level: before, the weakest competency capped the level). Certificates already issued are not re-issued by the scripts; the level shown on an existing certificate page follows the stored `overall_level`, so it can change.
Risks: (1) the Goethe `plan` selects rows `FOR UPDATE` (lock held until its rollback) - run it outside exam hours (evening traffic) so it cannot block a live submission; (2) a level that goes **down** for a student who already got a certificate may cause complaints - read the `counts` in the plan (`result X -> Y`, `A2 -> A1`) before applying; (3) a plan id mismatch aborts without a change (good); (4) the backup JSON contains student rows: keep it in `/var/backups/vizu/...`, never in the repo or chat.
Recommended safe execution (needs the owner's explicit go-ahead, SSH, a production task of its own): verified `pg_dump` backup with restore check -> `plan` of both (off-peak) and read the counts with the owner -> `apply --confirm <id> --backup-dir /var/backups/vizu/<stamp>/` one script at a time -> second `plan` must say "0 to change" -> spot-check one attempt of each kind through the admin UI -> note the audit entries. Rollback = restore only the touched rows from the JSON backup (never a full DB restore while students write).
### Live check (2026-12-09, authorised by the owner who supplied a new Gemini key)

- Local: `providers.synthesize("Hallo! Ich heiße Anna.", ["gemini"], "Kore")` -> WAV 24 kHz, 3.9 s; `providers.transcribe` of that WAV -> "Hallo! Ich heiße Anna." (confidence 0.99, observations in German). The text shows the style prefix is not read aloud.
- Production server after the deploy (overlay 89): the same round trip with "Guten Tag! Wie geht es dir?" -> 3.2 s WAV -> "Guten Tag. Wie geht es dir?" (confidence 1.0). TTS chain = `gemini`, STT = `gemini` (`gemini-flash-lite-latest`), pronunciation = `none`. Nothing was stored, no student data was used.
- Model list of the key contains `gemini-2.5-flash-preview-tts` and newer `gemini-3.x-*-tts` models: the adapter deliberately only drives the 2.5 family (see matrix).
- Still to do by a person: listen to all five dialogues once on a phone, answer with real speech (including mistakes), watch the first real students' retry rates in `/admin/dialog` statistics, tune `accept_accuracy` / `min_confidence`.
- Rollback: code = restore the files from `/var/backups/vizu/pre-dialog-20261209-012700/overlay-originals.tar` and delete the new ones listed in `dg_files.py`' NEW list (the tables may stay); the previous frontend slot `.next-a` is kept (`frontend/.deploy/active.env.prev`); the old `.env` is `env.before-gemini-key` in the same folder.