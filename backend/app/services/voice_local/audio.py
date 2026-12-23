"""Upload checks for the student's recorded answer: declared MIME + file signature + size / duration limits. Nothing is stored: the bytes live in memory (or a temp file during
speech-to-text) and are discarded after the attempt. The web client sends 16 kHz mono PCM WAV (works with every provider); other containers are accepted as a fallback."""

import struct

from fastapi import HTTPException

MAX_AUDIO_BYTES = 3_000_000  # a 30 s mono 16 kHz WAV is ~960 KB; webm / ogg answers are smaller
MIN_AUDIO_BYTES = 800
MAX_AUDIO_SECONDS = 30

_FAMILIES = {
    "wav": {"audio/wav", "audio/x-wav", "audio/wave", "audio/vnd.wave"},
    "ogg": {"audio/ogg", "application/ogg"},
    "webm": {"audio/webm", "video/webm"},
    "mp3": {"audio/mpeg", "audio/mp3"},
    "mp4": {"audio/mp4", "audio/x-m4a", "audio/m4a", "audio/aac"},
}
CANONICAL = {"wav": "audio/wav", "ogg": "audio/ogg", "webm": "audio/webm", "mp3": "audio/mpeg", "mp4": "audio/mp4"}


def sniff(data: bytes) -> str | None:
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if data[:3] == b"ID3" or (len(data) > 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return "mp3"
    if data[4:8] == b"ftyp":
        return "mp4"
    return None


def wav_info(data: bytes) -> tuple[int, int, int, float] | None:
    """(channels, sample rate, bits, seconds) of a PCM WAV, None when the header is not a plain PCM WAV."""
    try:
        pos, fmt, size = 12, None, None
        while pos + 8 <= len(data):
            chunk, length = data[pos : pos + 4], struct.unpack_from("<I", data, pos + 4)[0]
            if chunk == b"fmt ":
                tag, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", data, pos + 8)
                if tag != 1:
                    return None
                fmt = (channels, rate, bits)
            elif chunk == b"data":
                size = min(length, len(data) - pos - 8)
                break
            pos += 8 + length + (length & 1)
        if fmt is None or size is None or fmt[0] < 1 or fmt[1] < 8000 or fmt[2] not in (8, 16, 24, 32):
            return None
        return fmt[0], fmt[1], fmt[2], size / (fmt[1] * fmt[0] * fmt[2] // 8)
    except struct.error:
        return None


def check_upload(data: bytes, declared: str | None) -> tuple[str, float | None]:
    """Return (canonical mime, seconds or None). 400 / 413 / 415 error codes (UPPER_SNAKE) otherwise."""
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "AUDIO_TOO_LARGE")
    if len(data) < MIN_AUDIO_BYTES:
        raise HTTPException(400, "AUDIO_TOO_SHORT")
    kind = sniff(data)
    if kind is None:
        raise HTTPException(415, "AUDIO_FORMAT_UNSUPPORTED")
    mime = (declared or "").split(";")[0].strip().lower()
    if mime and mime not in _FAMILIES[kind] and mime != "application/octet-stream":
        raise HTTPException(415, "AUDIO_TYPE_MISMATCH")
    seconds = None
    if kind == "wav":
        info = wav_info(data)
        if info is None:
            raise HTTPException(415, "AUDIO_FORMAT_UNSUPPORTED")
        seconds = info[3]
        if seconds > MAX_AUDIO_SECONDS:
            raise HTTPException(413, "AUDIO_TOO_LONG")
        if seconds < 0.25:
            raise HTTPException(400, "AUDIO_TOO_SHORT")
    return CANONICAL[kind], seconds


def pcm_to_wav(pcm: bytes, rate: int = 24000, channels: int = 1, bits: int = 16) -> bytes:
    """Wrap raw PCM (the Gemini TTS answer) in a WAV header so every browser can play it."""
    block = channels * bits // 8
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * block, block, bits) + b"data" + struct.pack("<I", len(pcm))
    return header + pcm
