"""The level page loads each table once for all its lessons (app/services/lms/lesson_batch.py). It must show exactly what the lesson by
lesson computation shows, with a few dozen queries instead of hundreds."""

import contextlib
import os
import unittest
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestLevelPageBatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, event, select
        from sqlalchemy.orm import sessionmaker

        from app.models.b1_book import B1BookAnswers
        from app.models.grammar import Grammar
        from app.models.language import Language
        from app.models.lesson_skill import LessonSkillAttempt, ListeningQuestion, SkillExercise, SkillExerciseOption, SkillExerciseQuestion
        from app.models.listening import Listening
        from app.models.lms import LearningResource, StudentCompetencyProgress
        from app.models.reading import Reading
        from app.models.reading_question import ReadingQuestion
        from app.models.speaking import Speaking
        from app.models.student_progress import StudentProgress
        from app.models.student_speaking import StudentSpeaking
        from app.models.student_writing import StudentWriting
        from app.models.user import User
        from app.models.vocabulary import Vocabulary
        from app.models.writing import Writing
        from app.services.lms import structure

        cls.engine = create_engine(DB_URL)
        cls.queries = [0]
        event.listen(cls.engine, "before_cursor_execute", lambda *a: cls.queries.__setitem__(0, cls.queries[0] + 1))
        cls.Session = sessionmaker(bind=cls.engine, autoflush=False, expire_on_commit=False)
        tag = cls.tag = f"test-batch-{uuid.uuid4().hex[:6]}"
        cls.added, cls.published_before = [], {}
        with cls.Session() as db:
            if db.scalar(select(Language).where(Language.code == "de")) is None:
                db.add(Language(code="de", locale="de-DE", name="Deutsch"))
                db.commit()
            lessons = {}
            for level in ("A2", "B1"):
                structure.ensure_structure(db, level)
                module = structure.main_module(db, structure.level_course(db, level))
                lessons[level] = structure.level_lessons(db, module)[:3]
                for lesson in lessons[level]:
                    cls.published_before[lesson.id] = lesson.is_published
                    lesson.is_published = True
            user = User(email=f"{tag}@test.local", username=tag.replace("-", "_"), password_hash="x", is_active=True, is_verified=True,
                        is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", first_name="batch")
            db.add(user)
            db.commit()
            cls.user_id = user.id

            def add(model, **values):
                row = model(**values)
                db.add(row)
                db.flush()
                cls.added.append((model, row.id))
                return row

            now = datetime.now(timezone.utc)
            # every kind of task on two A2 lessons, partly answered; a second user's answers must not show up
            for number, lesson in enumerate(lessons["A2"][:2], start=1):
                for skill in ("UEBUNGEN", "GRAMMATIK", "WORTSCHATZ"):
                    exercise = add(SkillExercise, lesson_id=lesson.id, skill=skill, title=skill, is_published=True, content_id=f"{tag}-{skill}-{number}")
                    question = add(SkillExerciseQuestion, exercise_id=exercise.id, question="?", question_type="SINGLE_CHOICE")
                    add(SkillExerciseOption, question_id=question.id, option_text="a", is_correct=True, order_index=1)
                    add(SkillExerciseOption, question_id=question.id, option_text="b", is_correct=False, order_index=2)
                    if skill == "UEBUNGEN":
                        add(LessonSkillAttempt, user_id=user.id, lesson_id=lesson.id, skill=skill, exercise_id=exercise.id, attempt_number=1,
                            status="SUBMITTED", score=70 + number, started_at=now, submitted_at=now)
                writing = add(Writing, lesson_id=lesson.id, title="Schreiben", instruction="x", is_published=True, order_index=1, content_id=f"{tag}-w{number}")
                speaking = add(Speaking, lesson_id=lesson.id, title="Sprechen", topic="t", instruction="x", is_published=True, order_index=1, content_id=f"{tag}-s{number}")
                reading = add(Reading, lesson_id=lesson.id, title="Lesen", content="Text", is_published=True, order_index=1, content_id=f"{tag}-r{number}")
                add(ReadingQuestion, reading_id=reading.id, question="?", is_published=True)
                listening = add(Listening, lesson_id=lesson.id, title="Hören", audio_url="https://example.com/a.mp3", is_published=True, order_index=1,
                                content_id=f"{tag}-h{number}")
                add(ListeningQuestion, listening_id=listening.id, question="?")
                add(Vocabulary, lesson_id=lesson.id, german_word="Haus", translation="uy", is_published=True)
                add(Grammar, lesson_id=lesson.id, title="g", content="x", is_published=True)
                add(LearningResource, lesson_id=lesson.id, competency="ZUSAMMENFASSUNG", resource_type="LINK", title="r", external_url="https://example.com/r", is_published=True)
                if number == 1:
                    add(StudentWriting, user_id=user.id, writing_id=writing.id, answer_text="Hallo", status="SUBMITTED")
                    add(StudentSpeaking, user_id=user.id, speaking_id=speaking.id, status="GRADED", score=80)
                    add(LessonSkillAttempt, user_id=user.id, lesson_id=lesson.id, skill="LESEN", attempt_number=1, status="SUBMITTED", score=90, started_at=now, submitted_at=now)
                    add(LessonSkillAttempt, user_id=user.id, lesson_id=lesson.id, skill="HOEREN", listening_id=listening.id, attempt_number=1, status="IN_PROGRESS", started_at=now)
                    add(StudentCompetencyProgress, user_id=user.id, lesson_id=lesson.id, competency="ZUSAMMENFASSUNG")
                    add(StudentProgress, user_id=user.id, lesson_id=lesson.id)
            # a book lesson with answers, and one the student had finished before its book edition
            add(B1BookAnswers, user_id=user.id, lesson_id=lessons["B1"][0].id, answers={"learn": "1"}, submitted={})
            add(StudentProgress, user_id=user.id, lesson_id=lessons["B1"][1].id, lesson_completed=True)
            db.commit()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.lesson import Lesson
        from app.models.user import User

        with cls.Session() as db:
            for model, ident in reversed(cls.added):
                db.execute(delete(model).where(model.id == ident))
            for ident, published in cls.published_before.items():
                db.get(Lesson, ident).is_published = published
            db.execute(delete(User).where(User.id == cls.user_id))
            db.commit()
        cls.engine.dispose()

    def page(self, level, detail=True):
        from app.models.user import User
        from app.services.lms import progress

        with self.Session() as db:
            user = db.get(User, self.user_id)
            self.queries[0] = 0
            return progress.level_overview(db, user, level, detail=detail), self.queries[0]

    def one_by_one(self):
        """The same page without the shared loading."""
        from app.services.lms import lesson_batch

        return patch.object(lesson_batch, "batch", lambda db, ids: contextlib.nullcontext())

    def test_the_page_shows_the_same_with_far_fewer_queries(self):
        for level in ("A2", "B1"):
            for detail in (True, False):
                together, queries = self.page(level, detail)
                with self.one_by_one():
                    alone, alone_queries = self.page(level, detail)
                self.assertEqual(together, alone, (level, detail))
                self.assertLess(queries, 70, (level, detail))
                if detail:  # three published lessons here; one by one each of them costs 40 and more
                    self.assertGreater(alone_queries, 2 * queries, level)

    def test_every_lesson_state_is_the_same(self):
        from app.models.user import User
        from app.services.lms import lesson_batch, progress, structure

        for level in ("A2", "B1"):
            with self.Session() as db:
                user = db.get(User, self.user_id)
                module = structure.main_module(db, structure.level_course(db, level))
                lessons = structure.level_lessons(db, module)
                alone = [progress.compute(db, user, lesson) for lesson in lessons]
            with self.Session() as db:
                user = db.get(User, self.user_id)
                lessons = structure.level_lessons(db, structure.main_module(db, structure.level_course(db, level)))
                with lesson_batch.batch(db, [lesson.id for lesson in lessons]):
                    together = [progress.compute(db, user, lesson) for lesson in lessons]
            self.assertEqual(together, alone, level)
            if level == "A2":  # the answers above really count, so the comparison is not between two empty states
                states = {c["kind"]: c["progress_status"] for c in alone[0]["competencies"]}
                self.assertEqual((states["UEBUNGEN"], states["SPRECHEN"]), ("completed", "completed"))
            else:
                self.assertTrue(alone[1]["completed"])


if __name__ == "__main__":
    unittest.main()
