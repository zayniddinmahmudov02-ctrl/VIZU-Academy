"""Offline VIZU-Bot voice (Piper, German voice `de_DE-thorsten-medium`): synthesised inside this backend, no key, no quota, no network. Used by the Dialog TTS provider `piper`
(`providers._piper_tts`); the result is cached on disk by `tts.py` like every other provider.

The model is `<dir>/de_DE-thorsten-medium.onnx` (+ `.onnx.json`); `<dir>` is `DIALOG_PIPER_MODEL_DIR` or `/opt/vizu/models/piper`. It is loaded lazily, once per worker (~65 MB on disk)."""

import io
import logging
import threading
import wave
from pathlib import Path

from app.core.config import settings

log = logging.getLogger("vizu.dialog")
DEFAULT_DIR = "/opt/vizu/models/piper"
MODEL_NAME = "de_DE-thorsten-medium"
MAX_CHARS = 600
_lock = threading.Lock()
_voice = None
_voice_path: Path | None = None


class LocalTtsError(Exception):
    """The offline voice is not installed or failed. The message never contains a server path."""


def model_path() -> Path:
    return Path(settings.DIALOG_PIPER_MODEL_DIR or DEFAULT_DIR) / f"{MODEL_NAME}.onnx"


def available() -> bool:
    if not model_path().is_file():
        return False
    try:
        import piper_tts  # noqa: F401
    except ImportError:
        return False
    return True


def _get_voice():
    global _voice, _voice_path
    path = model_path()
    with _lock:
        if _voice is None or _voice_path != path:
            if not path.is_file():
                raise LocalTtsError(f"piper voice not found: {MODEL_NAME}")
            try:
                from piper_tts import PiperVoice
            except ImportError:
                raise LocalTtsError("piper-tts is not installed") from None
            _voice, _voice_path = PiperVoice.load(path), path
        return _voice


def synthesize(text: str, slow: bool = True) -> bytes:
    """A mono 16-bit WAV (22.05 kHz) with the spoken text. `slow` stretches the speech a little (learners)."""
    text = (text or "").strip()
    if not text:
        raise LocalTtsError("no text")
    voice = _get_voice()
    try:
        from piper_tts import SynthesisConfig

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            # the voice is not thread safe: one synthesis at a time per worker (a sentence takes well under a second)
            with _lock:
                voice.synthesize_wav(text[:MAX_CHARS], wav, SynthesisConfig(length_scale=1.2 if slow else 1.0))
        data = buf.getvalue()
    except LocalTtsError:
        raise
    except Exception as exc:  # noqa: BLE001 - onnx / phonemizer failures
        log.warning("dialog piper synthesis failed (%s)", type(exc).__name__)
        raise LocalTtsError(f"piper synthesis failed ({type(exc).__name__})") from None
    if len(data) < 2000:
        raise LocalTtsError("piper returned no audio")
    return data
