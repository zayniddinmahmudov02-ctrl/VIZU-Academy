"""Crossword files: room backgrounds (images), background music and word pronunciations (audio).

Every file lives under app/protected_storage (not under the public /uploads mount) with a random name and is reached only through the asset endpoints,
which look the name up in the database (a file nobody references is never served). Images are decoded with Pillow and re-encoded as WebP (services/battle/media);
audio is checked by extension, declared MIME type and the real bytes (MP3 / OGG / WAV / M4A = MP4 container without a video track), never trusted by name."""

import re
import uuid
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from app.services.a2_audio.assets import detect_format as detect_mp3
from app.services.battle import media

BACKGROUND_ROOT = Path("app/protected_storage/crossword-backgrounds")
MUSIC_ROOT = Path("app/protected_storage/crossword-music")
WORD_AUDIO_ROOT = Path("app/protected_storage/crossword-words")
BACKGROUND_MAX_SIDE = 2400
BACKGROUND_MIN_SIDE = 480

AUDIO_TYPES = {
    "mp3": ("audio/mpeg", {"audio/mpeg", "audio/mp3"}),
    "ogg": ("audio/ogg", {"audio/ogg", "application/ogg", "audio/x-ogg"}),
    "wav": ("audio/wav", {"audio/wav", "audio/x-wav", "audio/wave", "audio/vnd.wave"}),
    "m4a": ("audio/mp4", {"audio/mp4", "audio/x-m4a", "audio/m4a", "audio/mpeg4-generic"}),
}
# ISO base media "ftyp" brands that audio-only AAC files carry (iPhone / Android recorders, iTunes, ffmpeg)
M4A_BRANDS = {b"M4A ", b"M4B ", b"mp42", b"isom", b"iso2", b"mp41", b"3gp4", b"3gp5"}
_VIDEO_TRACK = re.compile(rb"hdlr.{8}vide", re.DOTALL)


def detect_audio(head: bytes) -> str | None:
    """'mp3' | 'ogg' | 'wav' | 'm4a' from the first bytes, None for anything else (executables, images, renamed files)."""
    if head[:4] == b"OggS":
        return "ogg"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "wav"
    if head[4:8] == b"ftyp" and head[8:12] in M4A_BRANDS:
        return "m4a"
    return "mp3" if detect_mp3(head) == "mp3" else None


def has_video_track(data: bytes) -> bool:
    """True when an MP4 container carries a video track (a movie renamed to .m4a): the handler box of a video track says 'vide'."""
    return _VIDEO_TRACK.search(data) is not None


def check_audio(data: bytes, filename: str | None, declared: str | None, max_bytes: int) -> tuple[str, str]:
    """(extension, MIME type) of a valid upload; HTTPException otherwise."""
    if not data:
        raise HTTPException(422, "AUDIO_EMPTY")
    if len(data) > max_bytes:
        raise HTTPException(413, "AUDIO_TOO_LARGE")
    kind = detect_audio(data[:16])
    if kind is None or (kind == "m4a" and has_video_track(data)):
        raise HTTPException(422, "AUDIO_INVALID")
    name = (filename or "").lower()
    if name and not name.endswith(f".{kind}"):
        raise HTTPException(422, "AUDIO_EXTENSION")
    mime = (declared or "").split(";")[0].strip().lower()
    if mime and mime != "application/octet-stream" and mime not in AUDIO_TYPES[kind][1]:
        raise HTTPException(422, "AUDIO_TYPE")
    return kind, AUDIO_TYPES[kind][0]


def store_audio(root: Path, data: bytes, ext: str) -> str:
    root.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    (root / name).write_bytes(data)
    return name


def audio_path(root: Path, name: str) -> Path:
    stem, _, ext = (name or "").rpartition(".")
    if ext not in AUDIO_TYPES or len(stem) != 32 or not all(c in "0123456789abcdef" for c in stem):
        raise HTTPException(404, "NOT_FOUND")
    path = root / name
    if not path.is_file():
        raise HTTPException(404, "NOT_FOUND")
    return path


def serve_audio(path: Path) -> FileResponse:
    ext = path.suffix.lstrip(".")
    return FileResponse(path, media_type=AUDIO_TYPES[ext][0], headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})


def delete_file(root: Path, name: str | None) -> None:
    if not name or "/" in name or "\\" in name or ".." in name:
        return
    try:
        (root / name).unlink(missing_ok=True)
    except OSError:
        pass


def store_background(data: bytes, filename: str | None, declared: str | None) -> str:
    webp, _, _ = media.normalise(data, filename, declared, BACKGROUND_MAX_SIDE, BACKGROUND_MIN_SIDE)
    return media.store(BACKGROUND_ROOT, webp)


def background_response(name: str) -> FileResponse:
    return media.serve(media.safe_path(BACKGROUND_ROOT, name), private=False)
