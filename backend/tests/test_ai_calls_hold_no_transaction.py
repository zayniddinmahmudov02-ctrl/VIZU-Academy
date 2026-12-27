"""The AI checks wait minutes for outside services (speech to text, then the grading model). No database transaction may stay
open meanwhile: production closes a connection that sits idle inside one (idle_in_transaction_session_timeout), and the result of the
check was lost. Here the limit is half a second and the fake services answer slower than that."""

import os
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from app.services.lesson_skills import ai_evaluation as ai
from app.services.lesson_skills import levels

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
SLOW = 1.2  # seconds; the connections below allow 0.5 s of idle time inside a transaction


def slow_model(prompt):
    time.sleep(SLOW)
    rubrics = levels.writing_rubric("A2") + levels.speaking_rubric("A2")
    return {"criteria": [{"key": c["key"], "score": c["max"], "comment": "ok"} for c in rubrics]}, "test-model"


class SlowSpeechToText:
    def transcribe(self, *args, **kwargs):
        from app.services.speech.speech_to_text_service import TranscriptionResult

        time.sleep(SLOW)
        return TranscriptionResult(text="Ich heiße Ali.", language="de", duration_seconds=5, confidence=0.9, provider="test", observations=None)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestLessonAiCallsHoldNoTransaction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, select
        from sqlalchemy.orm import sessionmaker

        from app.models.language import Language
        from app.models.speaking import Speaking
        from app.models.user import User
        from app.models.writing import Writing
        from app.services.a2_audio import assets
        from app.services.lms import structure

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        cls.strict = create_engine(DB_URL, connect_args={"options": "-c idle_in_transaction_session_timeout=500"})
        # like the application's own sessions (app.db.session)
        cls.StrictSession = sessionmaker(bind=cls.strict, autoflush=False, expire_on_commit=False)
        tag = uuid.uuid4().hex[:6]
        with cls.Session() as db:
            if db.scalar(select(Language).where(Language.code == "de")) is None:
                db.add(Language(code="de", locale="de-DE", name="Deutsch"))
                db.commit()
            structure.ensure_structure(db, "A2")
            lesson = assets.a2_lessons(db)[0]
            user = User(email=f"aitx-{tag}@test.local", username=f"aitx_{tag}", password_hash="x", is_active=True, is_verified=True,
                        is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", first_name="aitx")
            writing = Writing(lesson_id=lesson.id, title="Schreiben", instruction="Schreib etwas.", is_published=False, order_index=90,
                              ai_evaluation_enabled=True, content_id=f"test-aitx-w-{tag}")
            speaking = Speaking(lesson_id=lesson.id, title="Sprechen", topic="Vorstellen", instruction="Stell dich vor.", is_published=False,
                                order_index=90, ai_evaluation_enabled=True, content_id=f"test-aitx-s-{tag}")
            db.add_all([user, writing, speaking])
            db.commit()
            cls.user_id, cls.writing_id, cls.speaking_id = user.id, writing.id, speaking.id

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.lesson_skill import AiEvaluation
        from app.models.speaking import Speaking
        from app.models.user import User
        from app.models.writing import Writing

        with cls.Session() as db:
            db.execute(delete(AiEvaluation).where(AiEvaluation.user_id == cls.user_id))
            db.execute(delete(Writing).where(Writing.id == cls.writing_id))
            db.execute(delete(Speaking).where(Speaking.id == cls.speaking_id))
            db.execute(delete(User).where(User.id == cls.user_id))
            db.commit()
        cls.engine.dispose()
        cls.strict.dispose()

    def submission(self, model, **values):
        with self.Session() as db:
            row = model(user_id=self.user_id, status=ai.STATUS_SUBMITTED, **values)
            db.add(row)
            db.commit()
            return row.id

    def graded(self, model, ident):
        with self.Session() as db:
            row = db.get(model, ident)
            self.assertEqual((row.status, row.evaluation_error), (ai.STATUS_GRADED, None))
            return row

    def test_writing(self):
        from app.models.student_writing import StudentWriting

        ident = self.submission(StudentWriting, writing_id=self.writing_id, answer_text="Ich wohne in Berlin.")
        with self.StrictSession() as db, patch.object(ai, "call_gemini_json", slow_model):
            ai.evaluate_writing(db, ident)
        self.graded(StudentWriting, ident)

    def speaking(self, **values):
        from app.models.student_speaking import StudentSpeaking

        ident = self.submission(StudentSpeaking, speaking_id=self.speaking_id, storage_path="answer.webm", content_type="audio/webm",
                                duration_seconds=5, **values)
        with self.StrictSession() as db, patch.object(ai, "call_gemini_json", slow_model), \
                patch("app.services.speech.speech_to_text_service.SpeechToTextService", SlowSpeechToText):
            ai.evaluate_speaking(db, ident, Path("."))
        self.assertEqual(self.graded(StudentSpeaking, ident).transcript, "Ich heiße Ali.")

    def test_speaking_slow_transcription_and_model(self):
        self.speaking()

    def test_speaking_retry_with_a_stored_transcript(self):
        self.speaking(transcript="Ich heiße Ali.")


if __name__ == "__main__":
    unittest.main()
