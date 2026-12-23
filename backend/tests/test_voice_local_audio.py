"""Upload checks for the recorded voice (services/voice_local/audio.py): size, signature, declared MIME and duration limits."""

import io
import struct
import unittest
import wave

from fastapi import HTTPException

from app.services.voice_local import audio


def wav(seconds: float = 1.0, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<h", 100) * int(rate * seconds))
    return buf.getvalue()


class TestCheckUpload(unittest.TestCase):
    def code(self, data: bytes, declared: str | None = "audio/wav") -> str:
        with self.assertRaises(HTTPException) as ctx:
            audio.check_upload(data, declared)
        return ctx.exception.detail

    def test_a_valid_wav_returns_its_mime_and_length(self):
        mime, seconds = audio.check_upload(wav(1.0), "audio/wav")
        self.assertEqual(mime, "audio/wav")
        self.assertAlmostEqual(seconds, 1.0, places=2)

    def test_size_signature_mime_and_duration_limits(self):
        self.assertEqual(self.code(b"RIFF"), "AUDIO_TOO_SHORT")
        self.assertEqual(self.code(b"x" * (audio.MAX_AUDIO_BYTES + 1)), "AUDIO_TOO_LARGE")
        self.assertEqual(self.code(b"not audio at all" * 100), "AUDIO_FORMAT_UNSUPPORTED")
        self.assertEqual(self.code(wav(1.0), "audio/ogg"), "AUDIO_TYPE_MISMATCH")
        self.assertEqual(self.code(wav(audio.MAX_AUDIO_SECONDS + 2, rate=8000)), "AUDIO_TOO_LONG")


if __name__ == "__main__":
    unittest.main()
