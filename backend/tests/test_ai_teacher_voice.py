"""Focused tests for the AI Teacher's offline voice path; model calls are mocked and never use cloud providers."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch


class TestVoiceKnowledge(unittest.TestCase):
    def test_curated_grammar_answers_follow_the_question_language(self):
        from app.services.ai_teacher import voice_knowledge

        uzbek = voice_knowledge.answer("Dativni tushuntirib bering")
        german = voice_knowledge.answer("Was ist der Unterschied zwischen Akkusativ und Dativ?")

        self.assertEqual(uzbek["topic"], "cases-dativ-akkusativ")
        self.assertEqual(uzbek["language"], "uz")
        self.assertIn("Akkusativ", uzbek["answer"])
        self.assertEqual(german["language"], "de")
        self.assertIn("direkte Objekt", german["answer"])
        self.assertLessEqual(german["confidence"], 1.0)

    def test_auto_language_detection_handles_uzbek_latin_and_german(self):
        from app.services.ai_teacher import voice_knowledge

        self.assertEqual(voice_knowledge.detect_language("Bu grammatikani tushuntirib bering"), "uz")
        self.assertEqual(voice_knowledge.detect_language("O‘zbek tilida misol bering"), "uz")
        self.assertEqual(voice_knowledge.detect_language("Was ist der Akkusativ? Bitte erklären Sie den Unterschied."), "de")

    def test_answer_language_can_be_switched_independently_of_question_language(self):
        from app.services.ai_teacher import voice_knowledge

        german_question_uzbek_answer = voice_knowledge.answer("Was ist der Dativ?", "uz")
        uzbek_question_german_answer = voice_knowledge.answer("Dativni tushuntiring", "de")

        self.assertEqual(german_question_uzbek_answer["language"], "uz")
        self.assertIn("Akkusativ ko'pincha", german_question_uzbek_answer["answer"])
        self.assertEqual(uzbek_question_german_answer["language"], "de")
        self.assertIn("Akkusativ bezeichnet", uzbek_question_german_answer["answer"])

    def test_curated_knowledge_covers_requested_grammar_exams_and_skills(self):
        from app.services.ai_teacher import voice_knowledge

        required_topics = {
            "nominativ-subject", "akkusativ-articles", "dativ-pronouns", "genitiv-possession",
            "present-conjugation", "modal-verbs", "separable-verbs", "prateritum-tense",
            "futur-one", "negation-nicht-kein", "subordinate-weil-dass", "verbs-with-prepositions",
            "goethe-a1-exam", "goethe-b1-exam", "goethe-c1-exam", "telc-b1-exam",
            "exam-reading-strategy", "exam-listening-strategy", "exam-writing-strategy",
            "exam-speaking-strategy", "vocabulary-family", "vocabulary-food",
            "connectors-a1", "connectors-cause-result", "connectors-concession",
            "connectors-when-als-wenn", "connectors-purpose", "redemittel-opinion",
            "redemittel-clarification", "redemittel-formal-email", "multilevel-exam-overview",
            "exam-b2-strategy", "exam-c1-academic-writing",
        }
        self.assertTrue(required_topics.issubset(set(voice_knowledge.topic_ids())))

    def test_unmatched_question_is_not_invented_and_follow_up_uses_known_topic(self):
        from app.services.ai_teacher import voice_knowledge

        unknown = voice_knowledge.answer("Wie wird morgen das Wetter in Taschkent?")
        follow_up = voice_knowledge.answer("Mehr Beispiele bitte", previous_topic="cases-dativ-akkusativ")

        self.assertFalse(unknown["answered_from_knowledge"])
        self.assertIsNone(unknown["topic"])
        self.assertEqual(follow_up["topic"], "cases-dativ-akkusativ")

    def test_voice_knowledge_does_not_call_the_existing_ai_provider(self):
        from app.services.ai_teacher import service, voice_knowledge

        with patch.object(service, "call_model", side_effect=AssertionError("cloud provider must not be used")):
            answer = voice_knowledge.answer("Was ist Perfekt?")

        self.assertEqual(answer["topic"], "perfekt-tense")

    def test_database_managed_catalog_overrides_the_starter_entries(self):
        from app.services.ai_teacher import voice_knowledge

        managed = {
            "id": "cms-sample-rule",
            "category": "grammar",
            "title_de": "CMS Beispielregel",
            "title_uz": "CMS namunaviy qoida",
            "keywords": ["cms-sample-rule", "beispielregel"],
            "answer_de": "Diese geprüfte Antwort kommt aus dem Admin-Katalog.",
            "answer_uz": "Bu tasdiqlangan javob admin katalogidan.",
        }

        class FakeDb:
            def scalar(self, _statement):
                return {"entries": [managed]}

        result = voice_knowledge.answer("beispielregel", "de", db=FakeDb())
        self.assertEqual(result["topic"], "cms-sample-rule")
        self.assertEqual(result["answer"], managed["answer_de"])
        self.assertEqual(voice_knowledge.topic_ids(FakeDb()), ("cms-sample-rule",))


class TestVoiceServices(unittest.TestCase):
    def test_worker_client_rejects_non_loopback_targets(self):
        from fastapi import HTTPException

        from app.core.config import settings
        from app.services.ai_teacher import voice

        with patch.object(settings, "AI_TEACHER_VOICE_WORKER_TOKEN", "test-token"), \
                patch.object(settings, "AI_TEACHER_VOICE_WORKER_URL", "https://example.invalid"):
            with self.assertRaises(HTTPException) as raised:
                voice.worker_status()

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail, "VOICE_WORKER_UNAVAILABLE")

    def test_status_reports_unavailable_assets_and_does_not_expose_paths(self):
        from app.services.ai_teacher import voice

        with patch.object(voice, "_whisper_ready", return_value=False), \
                patch.object(voice.vosk_stt, "available", return_value=False), \
                patch.object(voice.local_tts, "available", return_value=False), \
                patch.object(voice, "_espeak_uzbek_ready", return_value=False), \
                patch.object(voice, "_uzbek_stt_ready", return_value=False), \
                patch.object(voice, "_language_id_ready", return_value=False):
            result = voice.status()

        self.assertFalse(result["external_ai"])
        self.assertFalse(result["stt"]["uzbek"]["available"])
        self.assertFalse(result["tts"]["uzbek"]["available"])
        self.assertFalse(result["limits"]["memory_limit_enforced"])
        self.assertNotIn("model_path", result)

    def test_gapiring_synthesis_returns_a_mono_24khz_wave_from_local_assets(self):
        import io
        import sys
        import tempfile
        import types
        import wave
        from pathlib import Path

        import numpy as np

        from app.core.config import settings
        from app.services.ai_teacher import voice

        class FakeGapiring:
            def __init__(self, model, **kwargs):
                self.model = model
                self.kwargs = kwargs

            def speak(self, text, **kwargs):
                self.request = (text, kwargs)
                return np.array([0.0, 0.25, -0.25, 0.0], dtype=np.float32)

        fake_module = types.ModuleType("gapiring")
        fake_module.Gapiring = FakeGapiring
        previous_model = voice._gapiring_model
        previous_path = voice._gapiring_model_path
        with tempfile.TemporaryDirectory() as temp_dir:
            model_dir = Path(temp_dir)
            for relative_path in voice._GAPIRING_REQUIRED_FILES:
                asset = model_dir / relative_path
                asset.parent.mkdir(parents=True, exist_ok=True)
                asset.write_bytes(b"asset")
            try:
                with patch.object(settings, "AI_TEACHER_VOICE_GAPIRING_MODEL_DIR", temp_dir), \
                        patch.dict(sys.modules, {"gapiring": fake_module}), \
                        patch.object(voice, "_gapiring_model", None), \
                        patch.object(voice, "_gapiring_model_path", None):
                    audio = voice._synthesize_gapiring("Assalomu alaykum")
                    with wave.open(io.BytesIO(audio), "rb") as wav:
                        self.assertEqual(wav.getnchannels(), 1)
                        self.assertEqual(wav.getframerate(), 24_000)
                        self.assertEqual(wav.getsampwidth(), 2)
                        self.assertEqual(wav.getnframes(), 4)
            finally:
                voice._gapiring_model = previous_model
                voice._gapiring_model_path = previous_path

    def test_transcription_uses_local_vosk_and_returns_no_audio(self):
        from app.services.ai_teacher import voice

        with patch.object(voice.audio, "check_upload", return_value=("audio/wav", 1.0)), \
                patch.object(voice, "_to_bounded_pcm", return_value=b"\x00\x00" * 16000), \
                patch.object(voice.vosk_stt, "available", return_value=True), \
                patch.object(voice.vosk_stt, "transcribe_pcm", return_value=SimpleNamespace(text="Was ist der Dativ?", confidence=0.9)), \
                patch.object(voice, "_throttle"), patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3):
            result = voice.transcribe("student-1", b"wav", "audio/wav", "de")

        self.assertEqual(result, {"text": "Was ist der Dativ?", "language": "de", "confidence": 0.9})

    def test_manual_uzbek_transcription_uses_the_local_uzbek_model(self):
        from app.services.ai_teacher import voice

        with patch.object(voice.audio, "check_upload", return_value=("audio/wav", 1.0)), \
                patch.object(voice, "_to_bounded_pcm", return_value=b"\x00\x00" * 16000), \
                patch.object(voice, "_uzbek_stt_ready", return_value=True), \
                patch.object(voice, "_uzbek_whisper_transcribe", return_value="Dativ haqida savol"), \
                patch.object(voice, "_throttle"), patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3):
            result = voice.transcribe("student-1", b"wav", "audio/wav", "uz")

        self.assertEqual(result, {"text": "Dativ haqida savol", "language": "uz", "confidence": None})

    def test_uzbek_whisper_runs_in_a_bounded_offline_child_without_passing_secrets(self):
        from types import SimpleNamespace

        from app.core.config import settings
        from app.services.ai_teacher import voice

        with patch.object(settings, "AI_TEACHER_VOICE_UZBEK_MODEL_DIR", r"D:\models\uzbek"), \
                patch.object(voice, "_uzbek_stt_ready", return_value=True), \
                patch.dict("os.environ", {"SECRET_KEY": "must-not-be-passed", "PATH": "C:\\Windows"}), \
                patch.object(voice.subprocess, "run", return_value=SimpleNamespace(
                    returncode=0, stdout="O‘zbekcha matn".encode("utf-8")
                )) as run:
            result = voice._uzbek_whisper_transcribe(b"\x01\x00")

        self.assertEqual(result, "O‘zbekcha matn")
        command = run.call_args.args[0]
        options = run.call_args.kwargs
        self.assertEqual(command[-1], r"D:\models\uzbek")
        self.assertEqual(options["input"], b"\x01\x00")
        self.assertEqual(options["timeout"], voice.WHISPER_TIMEOUT_SECONDS)
        self.assertEqual(options["env"]["HF_HUB_OFFLINE"], "1")
        self.assertNotIn("SECRET_KEY", options["env"])

    def test_auto_transcription_routes_uzbek_audio_to_the_uzbek_model(self):
        from app.services.ai_teacher import voice

        with patch.object(voice.audio, "check_upload", return_value=("audio/wav", 1.0)), \
                patch.object(voice, "_to_bounded_pcm", return_value=b"\x00\x00" * 16000), \
                patch.object(voice, "_detect_audio_language", return_value=("uz", 0.97)), \
                patch.object(voice, "_uzbek_stt_ready", return_value=True), \
                patch.object(voice, "_uzbek_whisper_transcribe", return_value="Bu Dativ haqida savol") as whisper, \
                patch.object(voice.vosk_stt, "transcribe_pcm", side_effect=AssertionError("German model must not receive auto audio")), \
                patch.object(voice, "_throttle"), patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3):
            result = voice.transcribe("student-1", b"wav", "audio/wav", "auto")

        whisper.assert_called_once_with(b"\x00\x00" * 16000)
        self.assertEqual(result, {"text": "Bu Dativ haqida savol", "language": "uz", "confidence": 0.97})

    def test_auto_transcription_routes_german_audio_to_vosk(self):
        from types import SimpleNamespace

        from app.services.ai_teacher import voice

        with patch.object(voice.audio, "check_upload", return_value=("audio/wav", 1.0)), \
                patch.object(voice, "_to_bounded_pcm", return_value=b"\x00\x00" * 16000), \
                patch.object(voice, "_detect_audio_language", return_value=("de", 0.99)), \
                patch.object(voice.vosk_stt, "available", return_value=True), \
                patch.object(voice.vosk_stt, "transcribe_pcm", return_value=SimpleNamespace(
                    text="Was ist der Dativ?", confidence=0.9
                )) as vosk, \
                patch.object(voice, "_throttle"), patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3):
            result = voice.transcribe("student-1", b"wav", "audio/wav", "auto")

        vosk.assert_called_once_with(b"\x00\x00" * 16000)
        self.assertEqual(result, {"text": "Was ist der Dativ?", "language": "de", "confidence": 0.9})

    def test_auto_transcription_fails_closed_without_a_language_id_model(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import voice

        with patch.object(voice.audio, "check_upload", return_value=("audio/wav", 1.0)), \
                patch.object(voice, "_to_bounded_pcm", return_value=b"\x00\x00" * 16000), \
                patch.object(voice, "_language_id_ready", return_value=False), \
                patch.object(voice.vosk_stt, "available", return_value=True), \
                patch.object(voice, "_throttle"), patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3), \
                self.assertRaises(HTTPException) as raised:
            voice.transcribe("student-1", b"wav", "audio/wav", "auto")

        self.assertEqual(raised.exception.status_code, 503)
        self.assertIn("VOICE_LANGUAGE_UNAVAILABLE", raised.exception.detail)

    def test_compressed_audio_is_also_limited_to_thirty_seconds(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import voice

        oversized_pcm = b"\x00\x00" * voice.vosk_stt.RATE * 31
        with patch.object(voice.audio, "check_upload", return_value=("audio/webm", None)), \
                patch.object(voice, "_to_bounded_pcm", return_value=oversized_pcm), \
                patch.object(voice, "_throttle"), patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3), \
                self.assertRaises(HTTPException) as raised:
            voice.transcribe("student-1", b"audio", "audio/webm", "de")

        self.assertEqual(raised.exception.status_code, 413)
        self.assertIn("AUDIO_TOO_LONG", raised.exception.detail)

    def test_memory_pressure_stops_admitting_inference(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import voice

        with patch.object(voice, "_process_rss_bytes", return_value=voice.MEMORY_ADMISSION_LIMIT_BYTES), \
                self.assertRaises(HTTPException) as raised:
            voice._acquire_inference()

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail, "VOICE_MEMORY_PRESSURE")

    def test_inference_queue_is_bounded(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import voice

        with voice._inference_condition:
            was_active, was_waiting = voice._inference_active, voice._inference_waiting
            voice._inference_active = True
            voice._inference_waiting = voice.MAX_INFERENCE_QUEUE
        try:
            with patch.object(voice, "_process_rss_bytes", return_value=1024 ** 3), \
                    self.assertRaises(HTTPException) as raised:
                voice._acquire_inference()
            self.assertEqual(raised.exception.detail, "VOICE_BUSY")
        finally:
            with voice._inference_condition:
                voice._inference_active = was_active
                voice._inference_waiting = was_waiting

    def test_voice_answer_reserves_existing_quota_without_persisting_audio_or_transcript(self):
        from app.services.ai_teacher import voice, voice_knowledge

        user = SimpleNamespace(id="student-1")
        db = object()
        expected = {"answer": "Dativ", "topic": "cases-dativ-akkusativ", "confidence": 0.9, "language": "uz", "answered_from_knowledge": True}
        with patch.object(voice, "_throttle"), patch.object(voice.service, "reserve", return_value=True) as reserve, \
                patch.object(voice.service, "usage", return_value={"remaining": 1}), \
                patch.object(voice_knowledge, "answer", return_value=expected), \
                patch.object(voice.service, "_save_exchange") as save:
            result = voice.ask(db, user, "Dativni tushuntir", "uz", None)

        reserve.assert_called_once()
        save.assert_not_called()
        self.assertEqual(result["answer"], "Dativ")


class TestVoiceRoutes(unittest.TestCase):
    def test_every_voice_route_requires_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.main import app

        client = TestClient(app)
        self.assertEqual(client.get("/api/v1/ai-teacher/voice/status").status_code, 401)
        self.assertEqual(client.get("/api/v1/ai-teacher/voice/languages").status_code, 401)
        self.assertEqual(client.post("/api/v1/ai-teacher/voice/transcribe", files={"audio": ("voice.wav", b"invalid", "audio/wav")}).status_code, 401)
        self.assertEqual(client.post("/api/v1/ai-teacher/voice/ask", json={"message": "Dativni tushuntir"}).status_code, 401)
        self.assertEqual(client.post("/api/v1/ai-teacher/voice/speak", json={"text": "Hallo", "language": "de"}).status_code, 401)
        self.assertEqual(client.post("/api/v1/ai-teacher/voice/feedback", json={"topic": "cases-dativ-akkusativ", "helpful": True}).status_code, 401)

    def test_knowledge_admin_requires_staff_and_content_editor_permissions(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from fastapi import HTTPException

        from app.api.dependencies.auth import require_content_editor
        from app.db.session import get_db
        from app.main import app

        client = TestClient(app)
        url = "/api/v1/admin/ai-teacher/voice/knowledge"
        self.assertEqual(client.get(url).status_code, 401)
        payload = {
            "id": "cms-auth-test",
            "category": "grammar",
            "title_de": "Test",
            "title_uz": "Sinov",
            "keywords": ["test"],
            "answer_de": "Antwort.",
            "answer_uz": "Javob.",
        }

        def deny_editor():
            raise HTTPException(status_code=403, detail="CONTENT_EDITOR_REQUIRED")

        app.dependency_overrides[get_db] = lambda: object()
        app.dependency_overrides[require_content_editor] = deny_editor
        try:
            denied = client.post(url, json=payload)
        finally:
            app.dependency_overrides.pop(get_db, None)
            app.dependency_overrides.pop(require_content_editor, None)
        self.assertEqual(denied.status_code, 403)


class TestVoiceWorkerRoutes(unittest.TestCase):
    def test_worker_health_is_local_and_inference_status_requires_internal_token(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.core.config import settings
        from app.services.ai_teacher.voice_worker import app

        with patch.object(settings, "AI_TEACHER_VOICE_WORKER_TOKEN", "worker-test-token"):
            client = TestClient(app)
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.get("/internal/status").status_code, 401)
            status = client.get(
                "/internal/status", headers={"Authorization": "Bearer worker-test-token"}
            )
            oversized = client.post(
                "/internal/transcribe",
                content=b"x" * (3_000_001),
                headers={
                    "Authorization": "Bearer worker-test-token",
                    "X-Vizu-Voice-User": "student-1",
                    "X-Vizu-Voice-Language": "de",
                    "Content-Type": "audio/wav",
                },
            )

        self.assertEqual(status.status_code, 200)
        self.assertFalse(status.json()["limits"]["memory_limit_enforced"])
        self.assertEqual(oversized.status_code, 413)


class TestVoiceKnowledgeAdminService(unittest.TestCase):
    def test_existing_entries_all_fit_the_admin_cms_schema(self):
        from dataclasses import asdict

        from app.services.ai_teacher import knowledge_admin, voice_knowledge

        for entry in voice_knowledge.ENTRIES:
            knowledge_admin.KnowledgeEntryPayload.model_validate(asdict(entry))

    def test_create_preserves_starter_catalog_and_audits_the_entry_id(self):
        from types import SimpleNamespace
        from uuid import uuid4

        from app.services.ai_teacher import knowledge_admin, voice_knowledge

        class FakeDb:
            def __init__(self):
                self.added = []

            def execute(self, *_args, **_kwargs):
                return None

            def scalar(self, _statement):
                return None

            def add(self, value):
                self.added.append(value)

        db = FakeDb()
        payload = knowledge_admin.KnowledgeEntryPayload(
            id="cms-new-topic",
            category="grammar",
            title_de="Neues Thema",
            title_uz="Yangi mavzu",
            keywords=["neues", "thema"],
            answer_de="Geprüfte deutsche Antwort.",
            answer_uz="Tasdiqlangan o'zbekcha javob.",
        )
        with patch.object(knowledge_admin, "write_audit") as audit:
            created = knowledge_admin.create_entry(db, payload, SimpleNamespace(id=uuid4()), None)

        self.assertEqual(created["id"], "cms-new-topic")
        self.assertEqual(len(db.added[0].value["entries"]), 62)
        self.assertEqual(len(voice_knowledge.ENTRIES), 61)
        audit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
