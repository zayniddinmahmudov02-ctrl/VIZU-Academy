from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ==================================================
    # APPLICATION
    # ==================================================
    APP_NAME: str = "VIZU Academy API"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    # Off unless explicitly enabled (DEBUG=true in a development .env).
    # A missing value never turns debug mode / SQL echo on.
    DEBUG: bool = False
    # Peers whose forwarding headers are believed (see app/core/client_ip.py).
    TRUSTED_PROXY_IPS: str = "127.0.0.1,::1"
    # Swagger UI (/docs) and /openapi.json map all ~1000 endpoints for anyone.
    # Unset = on everywhere except APP_ENV=production; API_DOCS_ENABLED=true forces it on.
    API_DOCS_ENABLED: bool | None = None

    # ==================================================
    # Storage
    # ==================================================
    STORAGE_PROVIDER: str = "local"
    UPLOAD_PATH: str = "uploads"

    # ==================================================
    # Cloudflare R2 (video storage)
    # ==================================================
    R2_ACCOUNT_ID: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    R2_BUCKET_NAME: str = ""
    R2_ENDPOINT: str = ""
    R2_REGION: str = "auto"

    # Presigned streaming URL lifetime, in seconds. 5 minutes per the
    # video-security spec — never issue longer-lived or permanent links.
    R2_SIGNED_URL_EXPIRE_SECONDS: int = 300

    # Video upload constraints, enforced in VideoService before any bytes
    # are written to storage.
    VIDEO_MAX_UPLOAD_SIZE_MB: int = 2048
    VIDEO_ALLOWED_CONTENT_TYPES: str = "video/mp4,video/webm,video/quicktime"

    # Chunked upload: each chunk is one HTTP request, so this must stay
    # well under whatever the edge (Cloudflare) allows through in a single
    # request — live-tested at 50MB OK / 100MB+ rejected with a 413 before
    # ever reaching this server, hence 25MB, not just "large but safe."
    VIDEO_UPLOAD_CHUNK_SIZE_MB: int = 25

    # An upload session (and its temp chunk files) older than this with no
    # successful /complete is treated as abandoned — browser closed,
    # network died, admin gave up — and swept by
    # VideoService.cleanup_stale_upload_sessions().
    VIDEO_UPLOAD_SESSION_MAX_AGE_HOURS: int = 24

    # Lifetime of the signed token embedded in a video's playback URL (see
    # create_video_stream_token) while local storage is active. Long enough
    # to cover one lesson-watching session including replays/seeking, short
    # enough that a leaked URL goes stale the same day. Distinct from
    # R2_SIGNED_URL_EXPIRE_SECONDS above, which is for the not-yet-active R2
    # backend and assumes a URL-refresh mechanism this player doesn't have.
    VIDEO_STREAM_TOKEN_EXPIRE_MINUTES: int = 240

    # ==================================================
    # API
    # ==================================================
    API_V1_PREFIX: str = "/api/v1"
    # Public site address used in generated links (download-page QR code).
    PUBLIC_SITE_URL: str = "https://vizu-deutsch.com"
    # Header statistics (services/site_stats): this many are added to the real number of students online (owner 2026-12-06, 0 = show the real number)
    SITE_STATS_ONLINE_BASE: int = 50

    # Public results on the Ma'lumot page (services/about_statistics): how long one computed snapshot is reused (seconds)
    ABOUT_STATISTICS_CACHE_SECONDS: int = 300

    # ==================================================
    # VIZU Coin (services/coin). Server-level master locks: the Admin Panel can only switch cash-out on while these are true, so opening it
    # needs a deliberate server configuration change by the owner (legal / payout-partner approval). Both default to false.
    # ==================================================
    COIN_CASHOUT_ALLOWED: bool = False
    COIN_LIVE_PAYOUT_ALLOWED: bool = False

    # ==================================================
    # CORS
    # ==================================================
    # Comma-separated list of extra allowed origins, e.g. the deployed
    # frontend's real domain(s) — "https://app.vizu.academy,https://vizu.academy".
    # localhost/127.0.0.1 (any port) are always allowed for local dev via
    # allow_origin_regex in main.py, so they don't need to be listed here.
    CORS_ALLOWED_ORIGINS: str = ""

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ALLOWED_ORIGINS.split(",")
            if origin.strip()
        ]

    # ==================================================
    # AI
    # ==================================================
    AI_PROVIDER: str = "openai"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5.5"

    # Mock Exam writing/speaking evaluation (Phase 4). Empty by default —
    # AIEvaluationService raises a clear, caught error rather than silently
    # no-opping when a key isn't configured; see app/services/mock_exam/ai_service.py.
    GEMINI_API_KEY: str = ""
    # "-latest" alias rather than a pinned version — a pinned model
    # (previously "gemini-2.0-flash") silently starts 404ing once Google
    # retires that specific version, which is exactly what broke this
    # setting before it was ever exercised end-to-end; confirmed live
    # against the API this key can actually reach.
    GEMINI_MODEL: str = "gemini-flash-latest"

    # Fallback model for both Gemini integrations that support one (the
    # bulk vocabulary "Wörter importieren" flow, ai_enrichment.py, and
    # the shared ai_content/gemini_client.py used by AI content
    # generation + the vocabulary_cleanup_and_generate script) — tried
    # only after GEMINI_MODEL's own retries are exhausted on a transient
    # (429/5xx) failure.
    #
    # NOT a guessed model name: verified live against the real Gemini
    # API on 2026-08-21 via app/scripts/check_gemini_models.py, using
    # the GEMINI_API_KEY configured at the time. ListModels confirmed
    # "gemini-flash-lite-latest" supports generateContent, and a real
    # generateContent call against it succeeded in ~0.8s. If this
    # environment's GEMINI_API_KEY differs from the one used for that
    # verification, re-run check_gemini_models.py to confirm the same
    # holds here before trusting this default — a wrong value here only
    # ever degrades to the primary model's own error (see
    # gemini_client.py/_call_gemini), never a harder failure, but "safe
    # to fail into" isn't the same as "confirmed for this key."
    GEMINI_FALLBACK_MODEL: str = "gemini-flash-lite-latest"

    # Speech-to-Text for VIZU-Multilevel Sprechen (app/services/speech/).
    # "gemini" (default, uses GEMINI_API_KEY — also reports what it hears
    # about pronunciation / fluency) or "openai" (Whisper, uses
    # OPENAI_API_KEY). SPEECH_TO_TEXT_MODEL empty = provider default
    # (gemini: GEMINI_MODEL then GEMINI_FALLBACK_MODEL; openai: whisper-1).
    # Keys stay server-side; nothing here is ever sent to the browser.
    SPEECH_TO_TEXT_PROVIDER: str = "gemini"
    SPEECH_TO_TEXT_MODEL: str = ""

    # AI subtitles of Medienwelt films (app/services/medien/subtitle_ai.py, background jobs in subtitle_jobs.py).
    # Speech-to-text: "gemini" (GEMINI_API_KEY) or "openai" (Whisper, OPENAI_API_KEY); translation: "gemini" or "google"
    # (Cloud Translation v2, GOOGLE_TRANSLATE_API_KEY). SUBTITLE_AI_MODEL empty = GEMINI_MODEL, then GEMINI_FALLBACK_MODEL.
    # A provider without its key is reported as "not configured" — nothing is ever faked. Keys never reach the browser.
    SUBTITLE_STT_PROVIDER: str = "gemini"
    SUBTITLE_TRANSLATE_PROVIDER: str = "gemini"
    SUBTITLE_AI_MODEL: str = ""
    # the subtitle agents (subtitle_agents.py): the listener / proofreader / translator try this fast model first (measured 2026-11-19: a 2-minute
    # German piece in ~5 s, clean timed lines); SUBTITLE_AI_MODEL / GEMINI_MODEL is the "strong" model the checker falls back to
    SUBTITLE_FAST_MODEL: str = "gemini-flash-lite-latest"
    # the proofreader agent: a text-only pass over every piece (German spelling, umlauts, punctuation; same lines, same times)
    SUBTITLE_PROOFREAD: bool = True
    GOOGLE_TRANSLATE_API_KEY: str = ""
    # length of one audio piece sent to the speech-to-text service (cut at a pause near this length)
    SUBTITLE_CHUNK_SECONDS: int = 180
    # the in-process worker that runs the jobs (off in tests: they run jobs directly)
    SUBTITLE_WORKER_ENABLED: bool = True
    # Musik bulk upload (up to 500 songs): metadata (ffprobe) of uploaded songs runs in this background queue, one file at a time
    SONG_PROCESSING_WORKER_ENABLED: bool = True

    # Optional: server-side generation of lesson content drafts with Claude
    # (admin content import, app/services/content_import/claude_client.py).
    # Empty key = feature reported as "not configured"; JSON import and
    # manual editing work without it. Never sent to the browser.
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-5-5"

    # AI Teacher (services/ai_teacher): by default it uses Gemini with GEMINI_API_KEY like the other AI features. When AI_TEACHER_BASE_URL is set
    # (an OpenAI-compatible gateway such as OmniRoute, e.g. http://host:20128/v1) the chat goes there with AI_TEACHER_API_KEY / AI_TEACHER_MODEL.
    AI_TEACHER_BASE_URL: str = ""
    AI_TEACHER_API_KEY: str = ""
    AI_TEACHER_MODEL: str = ""
    # AI Teacher fallback chain: after Gemini (and the gateway above) the chat tries every free OpenAI-compatible provider whose key is set, in
    # this order (empty key = skipped). Free-tier keys are created by the owner; model names can be changed here when a provider retires one.
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_STT_MODEL: str = "whisper-large-v3-turbo"  # speech-to-text fallback when the main provider fails (same GROQ_API_KEY)
    # Offline German voice models shared by the AI Teacher voice worker (services/voice_local). Empty path = /opt/vizu/models/vosk-model-small-de-0.15 and /opt/vizu/models/piper.
    # (The names keep the old DIALOG_ prefix because the production .env already uses them.)
    DIALOG_VOSK_MODEL_PATH: str = ""
    DIALOG_PIPER_MODEL_DIR: str = ""
    # Optional local multilingual STT / Uzbek TTS for AI Teacher voice. Empty paths disable these capabilities; there is never a cloud fallback.
    AI_TEACHER_VOICE_WHISPER_CPP_BIN: str = ""
    AI_TEACHER_VOICE_WHISPER_MODEL: str = ""
    AI_TEACHER_VOICE_UZBEK_MODEL_DIR: str = ""
    AI_TEACHER_VOICE_LANGUAGE_ID_MODEL_DIR: str = ""
    AI_TEACHER_VOICE_GAPIRING_MODEL_DIR: str = ""
    AI_TEACHER_VOICE_ESPEAK_NG_BIN: str = ""
    AI_TEACHER_VOICE_WORKER_URL: str = "http://127.0.0.1:8765"
    AI_TEACHER_VOICE_WORKER_TOKEN: str = ""
    AI_TEACHER_VOICE_MEMORY_STRESS_TESTED: bool = False
    CEREBRAS_API_KEY: str = ""
    CEREBRAS_MODEL: str = "gpt-oss-120b"
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "google/gemma-4-31b-it:free"
    MISTRAL_API_KEY: str = ""
    MISTRAL_MODEL: str = "mistral-small-latest"
    GITHUB_MODELS_TOKEN: str = ""
    GITHUB_MODELS_MODEL: str = "openai/gpt-4o-mini"
    NVIDIA_API_KEY: str = ""
    NVIDIA_MODEL: str = "meta/llama-3.3-70b-instruct"
    SAMBANOVA_API_KEY: str = ""
    SAMBANOVA_MODEL: str = ""  # set after listing the account's models (GET /v1/models); empty = the provider stays off

    # Bulk vocabulary generator text enrichment (see
    # app/services/vocabulary/ai_enrichment.py) — word-type/article/
    # plural/translation/example sentence, reusing GEMINI_API_KEY.
    # No vocabulary pronunciation-audio feature exists currently.

    # A2 Audio Manager (Admin -> Media Management, app/services/a2_audio):
    # the largest accepted file and the accepted formats (checked by file
    # content, not only by name). Same 100 MB as the Hören upload.
    A2_AUDIO_MAX_BYTES: int = 100 * 1024 * 1024
    A2_AUDIO_FORMATS: str = "mp3,m4a"

    # ==================================================
    # SECURITY
    # ==================================================
    SECRET_KEY: str
    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    # Login without "remember me": short, non-sliding refresh lifetime.
    REFRESH_TOKEN_SESSION_EXPIRE_HOURS: int = 24

    # Stateless password-reset JWTs (see core/security/jwt.py) live this
    # long before they're rejected regardless of use.

    # Shared passphrase for the Super Admin's second verification screen.
    # Never sent to or embedded in the frontend — compared server-side
    # only, in POST /auth/verify-admin-password. Must come from the
    # environment: there is no default, and while it is empty the
    # verification step refuses (503) instead of accepting anything.
    SUPER_ADMIN_VERIFICATION_PASSWORD: str = ""

    # ==================================================
    # TELEGRAM MINI APP
    # ==================================================
    # Empty by default — validate_telegram_init_data (core/security/
    # telegram.py) raises a clear config error rather than silently
    # accepting unverifiable data when this isn't set. Never sent to the
    # frontend; set only in the backend's own environment once the
    # Telegram BOT project issues a token.
    TELEGRAM_BOT_TOKEN: str = ""

    # Sign-in through the bot @vizu_academy_bot (services/auth/telegram_bot_login.py): the secret the bot process sends with
    # POST /auth/telegram-bot/link (header X-Vizu-Bot-Secret). Empty = that endpoint answers 404. Not the bot token.
    TELEGRAM_LOGIN_SECRET: str = ""

    # ==================================================
    # PHONE VERIFICATION (services/verification, docs/VIZU_PHONE_VERIFICATION.md)
    # ==================================================
    # Telegram channel: the bot's public username (no "@") for the deep link, and the secret Telegram sends back in the
    # X-Telegram-Bot-Api-Secret-Token header of every webhook call (empty = the webhook endpoint answers 404). The bot token itself is
    # TELEGRAM_BOT_TOKEN above. This backend never calls setWebhook by itself.
    TELEGRAM_BOT_USERNAME: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""
    # SMS channel: provider name ("" = SMS off, "eskiz", "mock" = tests / local only, refused in production). Credentials and sender
    # are provider specific (Eskiz: account e-mail + password, an approved sender / template). Never sent to the frontend.
    SMS_PROVIDER: str = ""
    SMS_API_LOGIN: str = ""
    SMS_API_SECRET: str = ""
    SMS_SENDER_ID: str = ""
    SMS_BASE_URL: str = ""
    # Text of the OTP message; Uzbek providers usually accept only pre-approved templates, so it must match the approved one.
    SMS_OTP_TEMPLATE: str = "VIZU Academy: Tasdiqlash kodingiz {code}. Kod 5 daqiqa amal qiladi. Uni hech kimga bermang."
    # Play Mobile (SMS_PROVIDER=playmobile; services/verification/providers/playmobile.py, official HTTP API send.smsxabar.uz/broker-api/send, HTTP Basic).
    # Credentials and the sender (originator, up to 11 characters) come from the provider; the OTP text above must be what the provider approved.
    # TEMPLATE_ID only when Play Mobile asks for one (never invented). CALLBACK_SECRET switches the delivery-report endpoint on: the base URL given
    # to Play Mobile is https://<site>/api/v1/sms/playmobile/<CALLBACK_SECRET> (they append /status); CALLBACK_IPS = optional comma separated allow-list.
    PLAYMOBILE_BASE_URL: str = "https://send.smsxabar.uz"
    PLAYMOBILE_API_LOGIN: str = ""
    PLAYMOBILE_API_PASSWORD: str = ""
    PLAYMOBILE_ORIGINATOR: str = ""
    PLAYMOBILE_TTL: int = 300
    PLAYMOBILE_TIMEOUT: int = 15
    PLAYMOBILE_TEMPLATE_ID: str = ""
    PLAYMOBILE_CALLBACK_SECRET: str = ""
    PLAYMOBILE_CALLBACK_IPS: str = ""
    # Optional DEDICATED verification bot: when set, the verification replies use this token instead of TELEGRAM_BOT_TOKEN (which stays the
    # Mini App login bot). Leave empty only when one bot serves both. Never nano_bot / telegram-cours2026.
    TELEGRAM_VERIFICATION_BOT_TOKEN: str = ""
    # Teacher notifications of the Mein-Weg lesson view ("send to teacher", services/lms/weg_notify.py): the bot that writes to the teachers and a
    # comma separated list of extra chat ids (e.g. a teachers' group). Empty token = no Telegram message (the in-app notification is always created).
    # Teachers with a linked Telegram account (users.telegram_id) get the message too. Never nano_bot / telegram-cours2026; the token only in .env.
    TEACHER_NOTIFY_BOT_TOKEN: str = ""
    TEACHER_NOTIFY_CHAT_IDS: str = ""
    # Mandatory verification (services/verification, api/dependencies/auth.py): when True every account needs a verified phone number before any API
    # except the verification / session endpoints answers. A server-side rollout switch only - no role, setting or request can turn it off.
    # Default False since 2026-12-12 (owner: verification is optional, skippable, started from Settings); True makes it mandatory again.
    # Tests that are not about verification set it to False (tests/conftest.py).
    # Since 2026-12-30 the site has no verification UI and no register phone field: switching this on again needs that field back
    # (an e-mail registration without a number would answer PHONE_REQUIRED).
    PHONE_VERIFICATION_REQUIRED: bool = False
    # Retention of verification challenge rows (services/verification/retention.py): hashes of dead challenges are cleared after 24 h, rows
    # are deleted after this many days (0 = keep). The verified number on the account and the override audit trail are never touched.
    PHONE_VERIFICATION_RETENTION_DAYS: int = 365

    # ==================================================
    # GROUP VIDEO LESSONS (LiveKit SFU)
    # ==================================================
    # LIVEKIT_URL: the wss:// address browsers connect to (sent with a join
    # token). LIVEKIT_API_URL: where the backend reaches the LiveKit server API
    # (empty = LIVEKIT_URL with ws→http). Key and secret sign join tokens and
    # verify webhooks; they never leave the backend. Any of URL/key/secret
    # empty = video lessons report "not configured" (rooms can still be
    # scheduled, nobody can join).
    LIVEKIT_URL: str = ""
    LIVEKIT_API_URL: str = ""
    LIVEKIT_API_KEY: str = ""
    LIVEKIT_API_SECRET: str = ""
    VIDEO_ROOM_TOKEN_TTL_SECONDS: int = Field(default=300, ge=60, le=3600)
    VIDEO_ROOM_MAX_PARTICIPANTS: int = Field(default=25, ge=2, le=500)
    # free special lessons (My Teacher): upper limit of one lesson's audience (students join muted, without camera)
    SPECIAL_LESSON_MAX_PARTICIPANTS: int = Field(default=100, ge=2, le=500)
    # background round that closes special-lesson rooms at their time limit and sends the reminders
    TEACHER_MARKET_SCHEDULER_ENABLED: bool = True
    # the time-limited A1–C1 action (services/vizu_pay/sale_action.py): the first moment WITHOUT it, ISO 8601 with offset (here: 2027-01-10 23:59:59
    # Asia/Tashkent is its last second). Empty = switched off.
    SALE_ACTION_ENDS_AT: str = "2027-01-11T00:00:00+05:00"
    # daily study reminders (Web Push). The private key lives only in the server's .env (python -m app.scripts.reminders_vapid)
    REMINDERS_ENABLED: bool = True
    VAPID_PUBLIC_KEY: str = ""
    VAPID_PRIVATE_KEY: str = ""
    VAPID_SUBJECT: str = "https://vizu-deutsch.com"
    # Multilevel Modelltest: AI grading of Schreiben / Sprechen in a background thread (mock_exam/multilevel_ai.py; off in APP_ENV=test)
    MULTILEVEL_AI_ENABLED: bool = True

    # ==================================================
    # DATABASE
    # ==================================================
    DATABASE_HOST: str
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str
    DATABASE_USER: str
    DATABASE_PASSWORD: str

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg://"
            f"{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}"
            f"/{self.DATABASE_NAME}"
        )

    @property
    def SQL_ECHO(self) -> bool:
        """SQL statement logging (incl. bound parameters): only with DEBUG
        explicitly on, and never in production."""
        return self.DEBUG and self.APP_ENV in ("development", "test")

    @property
    def API_DOCS(self) -> bool:
        if self.API_DOCS_ENABLED is not None:
            return self.API_DOCS_ENABLED
        return self.APP_ENV != "production"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()