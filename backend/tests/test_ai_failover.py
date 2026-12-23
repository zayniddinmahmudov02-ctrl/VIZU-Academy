"""services/ai_failover: every Gemini-only AI job falls back to the configured free providers; nothing configured keeps the original error;
audio parts never go to a text provider; speech-to-text falls back to Groq Whisper."""

import os
import tempfile
import unittest
from contextlib import ExitStack
from unittest.mock import patch

from app.services import ai_failover as fo
from app.services.lesson_skills import ai_evaluation as lesson_ai
from app.services.mock_exam import ai_service
from app.services.mock_exam.ai_service import AIServiceError
from app.services.speech import speech_to_text_service as stt
from app.services.vizu_multilevel import schreiben_evaluation_service as sch

KEYS = ("GROQ_API_KEY", "CEREBRAS_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY", "GITHUB_MODELS_TOKEN", "NVIDIA_API_KEY", "SAMBANOVA_API_KEY")


def keys(**values):
    stack = ExitStack()
    for name in KEYS:
        stack.enter_context(patch.object(fo.settings, name, values.get(name, "")))
    return stack


def gemini_down(*_a, **_k):
    raise AIServiceError("Gemini API error (403)")


class TestProviders(unittest.TestCase):
    def test_configured_follows_the_order_and_skips_empty_keys(self):
        with keys(NVIDIA_API_KEY="n", GROQ_API_KEY="g"):
            self.assertEqual([c[0] for c in fo.configured()], ["groq", "nvidia"])
        with keys():
            self.assertEqual(fo.configured(), [])

    def test_first_usable_answer_wins_and_errors_pass_on(self):
        calls = []

        def fake(base, key, model, prompt):
            calls.append(base)
            if "groq" in base:
                raise AIServiceError("HTTP 429")
            if "cerebras" in base:
                return "no json here"
            return 'Sure: {"score": 7}'

        with keys(GROQ_API_KEY="g", CEREBRAS_API_KEY="c", MISTRAL_API_KEY="m", NVIDIA_API_KEY="n"), patch.object(fo, "_post", fake):
            data, label = fo.chat_json("p")
        self.assertEqual(data, {"score": 7})
        self.assertTrue(label.startswith("mistral:"))
        self.assertEqual(len(calls), 3)  # nvidia was never asked

    def test_all_failed_reports_labels_without_secrets(self):
        with keys(GROQ_API_KEY="secret-g"), patch.object(fo, "_post", side_effect=AIServiceError("HTTP 500")):
            with self.assertRaises(AIServiceError) as cm:
                fo.chat_json("p")
        self.assertIn("groq:HTTP 500", str(cm.exception))
        self.assertNotIn("secret-g", str(cm.exception))

    def test_nothing_configured_keeps_the_original_error(self):
        original = AIServiceError("Gemini API error (403)")
        with keys():
            with self.assertRaises(AIServiceError) as cm:
                fo.fallback_json("p", original)
        self.assertIs(cm.exception, original)


class TestCallers(unittest.TestCase):
    def test_lesson_evaluation_falls_back(self):
        with keys(GROQ_API_KEY="g"), patch.object(lesson_ai, "_call_gemini_only", gemini_down), patch.object(fo, "_post", return_value='{"ok": 1}'):
            data, model = lesson_ai.call_gemini_json("p")
        self.assertEqual(data, {"ok": 1})
        self.assertTrue(model.startswith("groq:"))
        with keys(), patch.object(lesson_ai, "_call_gemini_only", gemini_down):
            with self.assertRaisesRegex(AIServiceError, "403"):
                lesson_ai.call_gemini_json("p")

    def test_gemini_success_never_touches_the_free_providers(self):
        with keys(GROQ_API_KEY="g"), patch.object(lesson_ai, "_call_gemini_only", return_value=({"a": 1}, "gemini-x")), \
                patch.object(fo, "_post", side_effect=AssertionError("must not be called")):
            self.assertEqual(lesson_ai.call_gemini_json("p"), ({"a": 1}, "gemini-x"))

    def test_assessment_engine_falls_back_for_text_only(self):
        with keys(GROQ_API_KEY="g"), patch.object(ai_service, "_call_gemini_only", gemini_down), patch.object(fo, "_post", return_value="free answer"):
            self.assertEqual(ai_service._call_gemini([{"text": "a"}, {"text": "b"}]), "free answer")

    def test_assessment_engine_never_sends_audio_to_a_text_provider(self):
        parts = [{"inline_data": {"mime_type": "audio/webm", "data": "AAAA"}}, {"text": "t"}]
        with keys(GROQ_API_KEY="g"), patch.object(ai_service, "_call_gemini_only", gemini_down), \
                patch.object(fo, "_post", side_effect=AssertionError("must not be called")):
            with self.assertRaisesRegex(AIServiceError, "403"):
                ai_service._call_gemini(parts)

    def test_schreiben_evaluation_falls_back(self):
        with keys(GROQ_API_KEY="g"), patch.object(sch, "_call_gemini_json", gemini_down), patch.object(fo, "_post", return_value='{"score": 3}'):
            self.assertEqual(sch._call_json("p"), {"score": 3})


class TestSpeechFallback(unittest.TestCase):
    def _audio(self):
        handle, path = tempfile.mkstemp(suffix=".webm")
        os.write(handle, b"audio")
        os.close(handle)
        self.addCleanup(os.unlink, path)
        return path

    def test_groq_whisper_answers_when_gemini_fails(self):
        class Down:
            def transcribe(self, *a):
                raise stt.SpeechToTextError("Gemini transcription failed: 403")

        result = stt.TranscriptionResult("hallo", "de", None, 0.9, "groq:whisper")
        with patch.object(stt.settings, "GEMINI_API_KEY", "x"), patch.object(stt.settings, "GROQ_API_KEY", "g"):
            service = stt.SpeechToTextService(provider="gemini")
        service.provider = Down()
        self.assertIsInstance(service.fallback, stt._GroqProvider)
        with patch.object(service.fallback, "transcribe", return_value=result):
            self.assertIs(service.transcribe(self._audio(), "audio/webm"), result)

    def test_groq_is_used_when_the_main_key_is_missing(self):
        with patch.object(stt.settings, "GEMINI_API_KEY", ""), patch.object(stt.settings, "GROQ_API_KEY", "g"):
            service = stt.SpeechToTextService(provider="gemini")
        self.assertIsInstance(service.provider, stt._GroqProvider)
        self.assertIsNone(service.fallback)
        self.assertEqual(service.provider.model, stt.settings.GROQ_STT_MODEL)

    def test_no_fallback_without_a_groq_key(self):
        with patch.object(stt.settings, "GEMINI_API_KEY", ""), patch.object(stt.settings, "GROQ_API_KEY", ""):
            with self.assertRaises(stt.SpeechToTextError):
                stt.SpeechToTextService(provider="gemini")


if __name__ == "__main__":
    unittest.main()
