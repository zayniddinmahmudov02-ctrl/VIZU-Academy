"""Cached VIZU-Bot audio. The text always comes from the server (a script turn with the student's captured slots filled in, a target sentence or a fixed phrase), so the
cache key is `sha256(provider-independent text + voice + speed)`: a static line is synthesised once and then served to every student from private storage; a personalised line
(for example with the student's name) is cached the same way under its own hash. Files are never public: the endpoint checks the session first and answers with
`Cache-Control: private, no-store`-style headers decided by the router."""

import hashlib
import logging
import threading
from pathlib import Path

from sqlalchemy.orm import Session

from app.services.dialog import providers, settings_store
from app.services.dialog.providers import ProviderError

log = logging.getLogger("vizu.dialog")
ROOT = Path("app/protected_storage/dialog-tts")
_locks: dict[str, threading.Lock] = {}
_guard = threading.Lock()
_EXT = {"audio/wav": "wav", "audio/mpeg": "mp3"}


def cache_key(text: str, voice: str, slow: bool) -> str:
    return hashlib.sha256(f"{text.strip()}|{voice}|{'slow' if slow else 'normal'}".encode("utf-8")).hexdigest()[:40]


def status(db: Session) -> dict:
    """What the client needs to know: does the server speak, or must the browser (speechSynthesis) do it."""
    cfg = settings_store.get_all(db)
    chain = providers.tts_chain(cfg["tts_provider"])
    return {"server_audio": bool(chain), "provider": chain[0] if chain else "browser", "slow": cfg["tts_speed"] == "slow"}


def _find(key: str) -> Path | None:
    for ext in _EXT.values():
        path = ROOT / f"{key}.{ext}"
        if path.is_file():
            return path
    return None


def get_audio(db: Session, text: str) -> tuple[Path, str]:
    """(file, mime) for the text; synthesises on the first request. ProviderError when no server TTS works (the client falls back to the browser voice)."""
    cfg = settings_store.get_all(db)
    chain = providers.tts_chain(cfg["tts_provider"])
    slow = cfg["tts_speed"] == "slow"
    voice = cfg["tts_voice"]
    key = cache_key(text, voice, slow)
    hit = _find(key)
    if hit:
        return hit, "audio/wav" if hit.suffix == ".wav" else "audio/mpeg"
    if not chain:
        raise ProviderError("no server TTS configured")
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:  # two students asking for the same new line cause one provider call
        hit = _find(key)
        if hit:
            return hit, "audio/wav" if hit.suffix == ".wav" else "audio/mpeg"
        data, mime, used = providers.synthesize(text, chain, voice, slow)
        ROOT.mkdir(parents=True, exist_ok=True)
        path = ROOT / f"{key}.{_EXT[mime]}"
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
        log.info("dialog tts synthesised provider=%s bytes=%d", used, len(data))
        return path, mime
