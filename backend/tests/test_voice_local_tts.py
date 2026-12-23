"""Offline German voice (services/voice_local/local_tts.py).

Unit tests fake the `piper_tts` package, so they need neither the package nor the voice. The last class runs the REAL voice and is skipped unless `piper_tts` is installed and
DIALOG_PIPER_MODEL_DIR (or /opt/vizu/models/piper) holds `de_DE-thorsten-medium.onnx`. No test makes a network call."""

import io
import sys
import tempfile
import types
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from app.core.config import settings
from app.services.voice_local import local_tts


class FakeVoice:
    last_config = None

    def synthesize_wav(self, text, wav, syn_config=None):
        FakeVoice.last_config = syn_config
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(22050)
        wav.writeframes(b"\x01\x00" * 22050)  # 1 s


def fake_piper():
    module = types.ModuleType("piper_tts")
    module.PiperVoice = types.SimpleNamespace(load=lambda path: FakeVoice())
    module.SynthesisConfig = lambda **kw: types.SimpleNamespace(**kw)
    return module


class TestLocalTts(unittest.TestCase):
    def setUp(self):
        local_tts._voice = None
        local_tts._voice_path = None
        self.dir = tempfile.TemporaryDirectory()
        (Path(self.dir.name) / f"{local_tts.MODEL_NAME}.onnx").write_bytes(b"x")
        self.patches = [patch.object(settings, "DIALOG_PIPER_MODEL_DIR", self.dir.name), patch.dict(sys.modules, {"piper_tts": fake_piper()})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.dir.cleanup()

    def test_synthesize_returns_a_wav_and_slow_stretches_the_speech(self):
        data = local_tts.synthesize("Guten Tag!", slow=True)
        with wave.open(io.BytesIO(data)) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, 22050))
        self.assertGreater(FakeVoice.last_config.length_scale, 1.0)
        local_tts.synthesize("Guten Tag!", slow=False)
        self.assertEqual(FakeVoice.last_config.length_scale, 1.0)

    def test_missing_voice_or_empty_text_are_clean_errors(self):
        with self.assertRaises(local_tts.LocalTtsError):
            local_tts.synthesize("   ")
        with patch.object(settings, "DIALOG_PIPER_MODEL_DIR", "/nonexistent/piper"):
            local_tts._voice = None
            self.assertFalse(local_tts.available())
            with self.assertRaises(local_tts.LocalTtsError) as ctx:
                local_tts.synthesize("Hallo")
        self.assertNotIn("/nonexistent", str(ctx.exception))


@unittest.skipUnless(local_tts.available(), "real voice test: install `piper-tts` and set DIALOG_PIPER_MODEL_DIR to the folder with de_DE-thorsten-medium.onnx")
class TestRealVoice(unittest.TestCase):
    def test_a_sentence_becomes_audio_of_a_plausible_length(self):
        data = local_tts.synthesize("Guten Tag! Wie heißt du?")
        with wave.open(io.BytesIO(data)) as w:
            seconds = w.getnframes() / w.getframerate()
        self.assertTrue(1.5 < seconds < 8, seconds)


if __name__ == "__main__":
    unittest.main()
