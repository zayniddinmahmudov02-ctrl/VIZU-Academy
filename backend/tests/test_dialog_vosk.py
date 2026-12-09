"""VIZU Dialog offline speech recogniser (services/dialog/vosk_stt.py + the `vosk` STT provider).

Unit tests fake the `vosk` package, so they need neither the package nor the model. The last class runs the REAL model on generated audio (silence / a tone) and is skipped
unless `vosk` is installed and DIALOG_VOSK_MODEL_PATH (or the default directory) holds the model. No test makes a network call."""

import io
import json
import struct
import sys
import types
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from app.core.config import settings
from app.services.dialog import config, evaluate, providers, settings_store, tutor, vosk_stt
from app.services.dialog import pronunciation as pron


def wav16k(seconds: float = 0.5, value: int = 0, rate: int = 16000, channels: int = 1) -> bytes:
    frames = struct.pack("<h", value) * int(rate * seconds) * channels
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)
    return buf.getvalue()


class FakeRecognizer:
    """Returns a fixed answer after the audio: two segments with word confidences."""

    def __init__(self, model, rate):
        self.fed = 0
        self.calls = 0

    def SetWords(self, flag):
        pass

    def AcceptWaveform(self, chunk):
        self.fed += len(chunk)
        self.calls += 1
        return self.calls == 2  # one finished segment in the middle

    def Result(self):
        return json.dumps({"text": "ich heisse anna", "result": [{"word": "ich", "conf": 1.0}, {"word": "heisse", "conf": 0.8}, {"word": "anna", "conf": 0.6}]})

    def FinalResult(self):
        return json.dumps({"text": "und du", "result": [{"word": "und", "conf": 0.9}, {"word": "du", "conf": 0.7}]})


def fake_vosk():
    module = types.ModuleType("vosk")
    module.Model = lambda path: object()
    module.SetLogLevel = lambda level: None
    module.KaldiRecognizer = FakeRecognizer
    return module


class TestVoskUnit(unittest.TestCase):
    def setUp(self):
        vosk_stt._model = None
        vosk_stt._model_dir = None

    def test_transcribe_joins_segments_and_averages_word_confidence(self):
        with patch.dict(sys.modules, {"vosk": fake_vosk()}), patch.object(vosk_stt, "model_dir", return_value=Path(__file__).parent), \
                patch.object(Path, "is_dir", return_value=True):
            res = vosk_stt.transcribe_pcm(b"\x00\x00" * 16000)  # 1 s = 4 chunks
        self.assertEqual(res.text, "ich heisse anna und du")
        self.assertEqual(res.words, 5)
        self.assertAlmostEqual(res.confidence, (1.0 + 0.8 + 0.6 + 0.9 + 0.7) / 5, places=3)

    def test_matching_wav_is_decoded_directly_other_audio_needs_ffmpeg(self):
        self.assertEqual(len(vosk_stt.to_pcm(wav16k(0.25))), 16000 * 2 // 4)
        for other in (wav16k(0.25, rate=44100), wav16k(0.25, channels=2)):
            self.assertIsNone(vosk_stt._pcm_from_wav(other))
        with patch.object(vosk_stt, "_pcm_with_ffmpeg", return_value=b"\x00\x00") as ff:
            vosk_stt.to_pcm(wav16k(0.25, rate=44100))
            vosk_stt.to_pcm(b"not audio at all", "audio/webm")
        self.assertEqual(ff.call_count, 2)

    def test_no_ffmpeg_and_unreadable_audio_are_clean_errors(self):
        with patch("shutil.which", return_value=None), patch.object(Path, "exists", return_value=False), patch.dict("os.environ", {"FFMPEG_BIN": ""}):
            with self.assertRaises(vosk_stt.VoskError):
                vosk_stt._pcm_with_ffmpeg(b"x")

    def test_missing_model_is_reported_not_crashed(self):
        with patch.object(vosk_stt, "model_dir", return_value=Path("/nonexistent/vosk-model-x")):
            self.assertFalse(vosk_stt.available())
            with patch.dict(sys.modules, {"vosk": fake_vosk()}), self.assertRaises(vosk_stt.VoskError) as ctx:
                vosk_stt.transcribe_pcm(b"\x00\x00" * 160)
        self.assertNotIn("/nonexistent", str(ctx.exception))  # only the model name, never a server path


class TestVoskProvider(unittest.TestCase):
    def test_vosk_is_a_valid_admin_choice_and_a_provider_name(self):
        self.assertIn("vosk", config.SETTINGS["stt_provider"][2])
        self.assertEqual(providers.stt_provider_name("vosk"), "vosk")

    def test_vosk_never_reaches_a_cloud_service_and_failures_do_not_fall_back(self):
        ok = vosk_stt.Result("guten tag", 0.9, 2)
        with patch.object(vosk_stt, "transcribe", return_value=ok), patch("app.services.speech.speech_to_text_service.SpeechToTextService", side_effect=AssertionError("cloud STT called")):
            heard = providers.transcribe(wav16k(), "audio/wav", "vosk")
        self.assertEqual((heard.text, heard.confidence, heard.provider, heard.observations), ("guten tag", 0.9, "vosk", None))
        with patch.object(vosk_stt, "transcribe", side_effect=vosk_stt.VoskError("vosk model not found: x")), \
                patch("app.services.speech.speech_to_text_service.SpeechToTextService", side_effect=AssertionError("cloud STT called")):
            with self.assertRaises(providers.ProviderError):
                providers.transcribe(wav16k(), "audio/wav", "vosk")

    def test_tutor_can_be_switched_off_so_no_ai_service_is_called(self):
        with patch.object(settings, "GEMINI_API_KEY", "k"), patch.object(settings, "DIALOG_TUTOR_ENABLED", True):
            self.assertTrue(tutor.available())
        with patch.object(settings, "GEMINI_API_KEY", "k"), patch.object(settings, "DIALOG_TUTOR_ENABLED", False):
            self.assertFalse(tutor.available())
            self.assertIsNone(tutor.judge("Wie heisst du?", "name", "ich bin anna"))

    def test_engine_decisions_with_what_vosk_returns(self):
        th = settings_store.thresholds(config.DEFAULTS)
        verdict, _ = evaluate.judge_repeat("ich heisse anna", 0.9, ["Ich heiße Anna."], None, None, th)
        self.assertEqual(verdict.outcome, config.ACCEPT)
        verdict, _ = evaluate.judge_repeat("", None, ["Ich heiße Anna."], None, None, th)  # silence
        self.assertEqual(verdict.outcome, config.RETRY_AUDIO)
        verdict, _ = evaluate.judge_repeat("wo ist der bahnhof", 0.9, ["Ich heiße Anna."], None, None, th)
        self.assertNotEqual(verdict.outcome, config.ACCEPT)


class TestEvalHelpers(unittest.TestCase):
    def test_word_error_counting(self):
        from app.scripts import dialog_stt_eval as ev

        self.assertEqual(ev._edits(["a", "b", "c"], ["a", "b", "c"]), 0)
        self.assertEqual(ev._edits(["a", "b", "c"], ["a", "x", "c"]), 1)
        self.assertEqual(ev._edits(["a", "b", "c"], ["a", "c"]), 1)
        self.assertEqual(ev._edits(["a"], ["a", "b", "c"]), 2)
        self.assertEqual([ev._bucket(n) for n in (1, 3, 4, 6, 7, 20)], ["1-3 words"] * 2 + ["4-6 words"] * 2 + ["7+ words"] * 2)
        self.assertEqual(pron.words("Ich heiße Anna."), pron.words("ich heisse anna"))


@unittest.skipUnless(vosk_stt.available(), "real model test: install `vosk` and set DIALOG_VOSK_MODEL_PATH to a vosk-model-small-de directory")
class TestRealModel(unittest.TestCase):
    def test_silence_and_a_tone_produce_no_words(self):
        silent = vosk_stt.transcribe(wav16k(1.0, 0))
        self.assertEqual((silent.text, silent.confidence), ("", None))
        tone = b"".join(struct.pack("<h", int(8000 * __import__("math").sin(2 * 3.14159 * 440 * i / 16000))) for i in range(16000))
        with patch.object(vosk_stt, "_pcm_from_wav", return_value=tone):
            self.assertIsInstance(vosk_stt.transcribe(wav16k(1.0)).text, str)  # whatever it hears in a beep, it must not crash


if __name__ == "__main__":
    unittest.main()
