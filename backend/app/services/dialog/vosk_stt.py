"""Offline speech-to-text for VIZU Dialog: a small German Vosk (Kaldi) model that runs inside this backend process.

No network, no API key, no paid or third-party AI service: the recording never leaves the server and is discarded by the caller. Selected with the Dialog STT provider "vosk"
(`DIALOG_STT_PROVIDER=vosk` or the admin setting). The model directory comes from `DIALOG_VOSK_MODEL_PATH` (default `/opt/vizu/models/vosk-model-small-de-0.15`).

It is a trained recogniser (a small acoustic + language model), not a rule: it recognises FREE German speech word by word and returns a per-word confidence, which is averaged. What it
cannot do is be perfect: the small model is weaker than cloud models on long, rare-word or accented speech. The accuracy that was MEASURED is in docs/VIZU_DIALOG.md ("Offline recognition").
The decision whether an answer is accepted stays with `evaluate.py` (deterministic word comparison), exactly as with every other provider.

The web client sends 16 kHz mono 16-bit PCM WAV, which is decoded directly; any other container is converted with ffmpeg when it is installed."""

import json
import logging
import os
import shutil
import subprocess
import threading
import wave
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from app.core.config import settings
from app.services.dialog import audio

log = logging.getLogger("vizu.dialog")
RATE = 16000
DEFAULT_MODEL_DIR = "/opt/vizu/models/vosk-model-small-de-0.15"
CHUNK_BYTES = 8000  # 0.25 s of 16 kHz 16-bit mono
MAX_SECONDS = 60

_lock = threading.Lock()
_model = None
_model_dir: str | None = None


class VoskError(Exception):
    """The offline recogniser is not usable or the audio cannot be decoded. The message never contains a path outside the model name."""


@dataclass
class Result:
    text: str
    confidence: float | None  # mean per-word confidence 0..1, None when no word was recognised
    words: int


def model_dir() -> Path:
    return Path(settings.DIALOG_VOSK_MODEL_PATH or DEFAULT_MODEL_DIR)


def available() -> bool:
    """True when the `vosk` package imports and the model directory exists (cheap: the model itself is loaded on the first recognition)."""
    try:
        import vosk  # noqa: F401
    except Exception:  # noqa: BLE001 - not installed
        return False
    return (model_dir() / "am").is_dir()


def _get_model():
    global _model, _model_dir
    path = model_dir()
    with _lock:
        if _model is None or _model_dir != str(path):
            try:
                from vosk import Model, SetLogLevel
            except Exception:  # noqa: BLE001
                raise VoskError("vosk package is not installed") from None
            if not (path / "am").is_dir():
                raise VoskError(f"vosk model not found: {path.name}")
            SetLogLevel(-1)
            _model = Model(str(path))
            _model_dir = str(path)
            log.info("dialog vosk model loaded: %s", path.name)
        return _model


def _pcm_from_wav(data: bytes) -> bytes | None:
    """The PCM frames of a 16 kHz mono 16-bit WAV, None for any other WAV."""
    info = audio.wav_info(data)
    if info is None or info[:3] != (1, RATE, 16):
        return None
    try:
        with wave.open(BytesIO(data)) as w:
            return w.readframes(w.getnframes())
    except (wave.Error, EOFError):
        return None


def _pcm_with_ffmpeg(data: bytes) -> bytes:
    exe = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or next((p for p in ("/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg") if Path(p).exists()), None)
    if not exe:
        raise VoskError("audio is not 16 kHz mono WAV and ffmpeg is not installed")
    try:
        done = subprocess.run([exe, "-v", "error", "-i", "pipe:0", "-t", str(MAX_SECONDS), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "pipe:1"], input=data, capture_output=True, timeout=30)
    except (subprocess.TimeoutExpired, OSError):
        raise VoskError("audio conversion failed") from None
    if done.returncode != 0 or not done.stdout:
        raise VoskError("audio could not be decoded")
    return done.stdout


def transcribe_pcm(pcm: bytes) -> Result:
    """Recognise 16 kHz mono 16-bit PCM. Segments are joined; confidence = mean of the per-word confidences."""
    from vosk import KaldiRecognizer

    model = _get_model()
    rec = KaldiRecognizer(model, RATE)
    rec.SetWords(True)
    parts: list[dict] = []
    for i in range(0, min(len(pcm), MAX_SECONDS * RATE * 2), CHUNK_BYTES):
        if rec.AcceptWaveform(pcm[i:i + CHUNK_BYTES]):
            parts.append(json.loads(rec.Result()))
    parts.append(json.loads(rec.FinalResult()))
    text = " ".join(p.get("text", "").strip() for p in parts if p.get("text", "").strip())
    confs = [float(w["conf"]) for p in parts for w in p.get("result", []) if isinstance(w.get("conf"), (int, float))]
    return Result(text, round(sum(confs) / len(confs), 4) if confs else None, len(text.split()))


def to_pcm(data: bytes, mime: str = "audio/wav") -> bytes:
    """16 kHz mono 16-bit PCM of an upload: a matching WAV is used as it is, anything else goes through ffmpeg."""
    pcm = _pcm_from_wav(data) if mime in ("audio/wav", "audio/x-wav", "audio/wave") else None
    return pcm if pcm is not None else _pcm_with_ffmpeg(data)


def transcribe(data: bytes, mime: str = "audio/wav") -> Result:
    return transcribe_pcm(to_pcm(data, mime))
