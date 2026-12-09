"""VIZU Dialog constants: levels, scenes, limits, the fixed VIZU-Bot phrases and the admin-tunable settings (defaults + validation table).

The bot only ever speaks text the SERVER chose (a script turn, the target sentence or one of PHRASES): the client never sends text to be synthesised."""

LEVELS = ("A1", "A2", "B1", "B2", "C1")
SCENES = ("intro", "cafe", "supermarket", "city", "day")

MAX_AUDIO_BYTES = 3_000_000  # a 30 s mono 16 kHz WAV is ~960 KB; webm / ogg answers are smaller
MIN_AUDIO_BYTES = 800
MAX_AUDIO_SECONDS = 30
MAX_TEXT_CHARS = 300
STALE_SESSION_DAYS = 30

# per-user request limits (in memory): bucket -> (requests, seconds)
THROTTLE = {"read": (120, 60), "answer": (24, 60), "audio": (90, 60), "start": (30, 60)}

# VIZU-Bot's fixed lines (code -> (German, Uzbek)). Cached audio is shared by every student.
PHRASES = {
    "retry": ("Bitte wiederhole den Satz.", "Iltimos, jumlani takrorlang."),
    "listen": ("Hör gut zu.", "Yaxshilab quloq soling."),
    "try_again": ("Versuch es noch einmal.", "Yana bir bor urinib koʻring."),
    "good": ("Sehr gut!", "Juda yaxshi!"),
    "correct": ("Das ist richtig!", "Bu toʻgʻri!"),
    "great": ("Prima! Weiter geht's!", "Zoʻr! Davom etamiz!"),
    "speak_again": ("Bitte sprich noch einmal. Ich habe dich nicht gut verstanden.", "Iltimos, yana gapiring. Sizni yaxshi tushunmadim."),
    "answer_again": ("Antworte bitte noch einmal.", "Iltimos, yana bir bor javob bering."),
    "no_problem": ("Kein Problem. Machen wir weiter.", "Hechqisi yoʻq. Davom etamiz."),
    "done": ("Super! Du hast den Dialog geschafft!", "Ajoyib! Siz dialogni tugatdingiz!"),
}
PRAISE = ("good", "correct", "great")

# admin-tunable values: key -> (default, kind, lo, hi, description). kind: int | choice (allowed values in `lo`)
SETTINGS: dict[str, tuple] = {
    "tts_provider": ("", "choice", ("", "gemini", "openai", "google", "piper", "browser"), None, "Text-to-Speech provider ('' = the backend default DIALOG_TTS_PROVIDER; piper = offline voice on this server, no key / quota)"),
    "stt_provider": ("", "choice", ("", "gemini", "openai", "groq", "vosk"), None, "Speech-to-Text provider ('' = DIALOG_STT_PROVIDER, then SPEECH_TO_TEXT_PROVIDER; vosk = offline model on this server, no cloud)"),
    "pron_provider": ("", "choice", ("", "none", "azure"), None, "Pronunciation provider ('' = DIALOG_PRONUNCIATION_PROVIDER). azure = phoneme scores"),
    "tts_voice": ("", "choice", ("", "Kore", "Puck", "Charon", "Aoede", "Zephyr", "nova", "alloy", "shimmer", "de-DE-Neural2-G", "de-DE-Neural2-H"), None, "Voice name ('' = provider default)"),
    "tts_speed": ("slow", "choice", ("slow", "normal"), None, "Speaking speed of VIZU-Bot (A1: slow)"),
    "accept_accuracy": (75, "int", 40, 100, "Minimum word accuracy (%) for a repeated sentence"),
    "min_pronunciation": (60, "int", 0, 100, "Minimum provider pronunciation score (only used when a provider returns one)"),
    "min_confidence": (30, "int", 0, 100, "Below this recognition confidence (%) the student is asked to speak again"),
    "max_retries": (3, "int", 1, 6, "Attempts per turn before VIZU-Bot moves on (the turn counts as assisted)"),
    "allowed_errors": (1, "int", 0, 3, "Small flaws accepted as correct: a repeated sentence of 3+ words (or an answer) with up to this many wrong / missing words still counts (0 = strict)"),
    "daily_attempt_limit": (400, "int", 20, 5000, "Voice / typed answers one student may send per day"),
}
DEFAULTS = {key: spec[0] for key, spec in SETTINGS.items()}

# the two Azure-style thresholds can also be set per topic (`dialog_topics.pron_config`) and per turn (`dialog_turns.pron`)
PRON_KEYS = ("accept_accuracy", "min_pronunciation", "min_confidence", "max_retries", "allowed_errors")

# outcomes of one attempt
ACCEPT = "ACCEPT"
RETRY_PRONUNCIATION = "RETRY_PRONUNCIATION"  # the meaning / words are right, the pronunciation is weak
RETRY_ANSWER = "RETRY_ANSWER"  # wrong or incomplete answer
RETRY_AUDIO = "RETRY_AUDIO"  # nothing / unclear audio, low recognition confidence
ASSISTED = "ASSISTED"  # retries used up: the dialogue goes on, the turn does not count as mastered
OUTCOMES = (ACCEPT, RETRY_PRONUNCIATION, RETRY_ANSWER, RETRY_AUDIO, ASSISTED)
