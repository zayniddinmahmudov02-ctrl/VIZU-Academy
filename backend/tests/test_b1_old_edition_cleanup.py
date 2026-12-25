"""b1_old_edition_cleanup: first-edition B1 rows ("vizu-b1-…") without student data are deleted, rows with student data are kept hidden with their data,
the book edition ("b1b-…") and other content ids are never touched. Needs VIZU_WB_TEST_DB_URL (+ DATABASE_NAME the same), migrated to head."""

import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestB1OldEditionCleanup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.user import User

        cls.engine = create_engine(DB_URL)
        cls.db = sessionmaker(bind=cls.engine, expire_on_commit=False)()
        s, tag = cls.db, uuid.uuid4().hex[:6]
        cls.tag = tag
        cls.user = User(email=f"b1c-{tag}@test.local", username=f"b1c_{tag}", password_hash="x", is_active=True, is_verified=True,
                        is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", first_name="b", last_name="Tester")
        lang = Language(code=f"c{tag}", locale=f"c-{tag}", name=f"B1clean {tag}")
        s.add_all([cls.user, lang])
        s.flush()
        course = Course(language_id=lang.id, level="B1", title=f"B1 clean {tag}", order_index=1, is_active=True)
        s.add(course)
        s.flush()
        module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
        s.add(module)
        s.flush()
        cls.lesson = Lesson(module_id=module.id, number=1, title="L1", duration=10, is_published=True)
        s.add(cls.lesson)
        s.commit()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.language import Language
        from app.models.user import User

        s = cls.db
        s.rollback()
        s.execute(delete(Language).where(Language.code == f"c{cls.tag}"))
        s.execute(delete(User).where(User.id == cls.user.id))
        s.commit()
        s.close()
        cls.engine.dispose()

    def test_plan_apply_keeps_student_data_and_the_book_edition(self):
        from sqlalchemy import select

        from app.models.reading import Reading
        from app.models.vocabulary import Vocabulary, VocabularyUserWord
        from app.models.writing import Writing
        from app.scripts import b1_old_edition_cleanup as cleanup

        s, lid = self.db, self.lesson.id
        old_reading = Reading(lesson_id=lid, title="Alt Lesen", content="x", order_index=1, content_id="vizu-b1-lesen-1", is_published=True)
        old_writing = Writing(lesson_id=lid, title="Alt Schreiben", instruction="x", order_index=1, content_id="vizu-b1-schreiben-1", is_published=True)
        book_writing = Writing(lesson_id=lid, title="Buch Schreiben", instruction="x", order_index=2, content_id="b1b-L01-s1", is_published=True)
        manual = Writing(lesson_id=lid, title="Von Hand", instruction="x", order_index=3, content_id="manual-1", is_published=True)
        word_free = Vocabulary(lesson_id=lid, german_word="alt", translation="eski", order_index=1, content_id="vizu-b1-w-1", is_published=True)
        word_used = Vocabulary(lesson_id=lid, german_word="Wort", translation="so'z", order_index=2, content_id="vizu-b1-w-2", is_published=True)
        s.add_all([old_reading, old_writing, book_writing, manual, word_free, word_used])
        s.flush()
        s.add(VocabularyUserWord(user_id=self.user.id, vocabulary_id=word_used.id, saved=True, learned=True))
        s.commit()
        ids = [self.lesson.id]

        plan = cleanup.build_plan(s, ids)
        self.assertEqual({r.content_id for _, _, _, r in plan["delete"]}, {"vizu-b1-lesen-1", "vizu-b1-schreiben-1", "vizu-b1-w-1"})
        self.assertEqual({r.content_id for _, _, _, r in plan["keep"]}, {"vizu-b1-w-2"})
        self.assertEqual({r.content_id for r in plan["other"]}, {"manual-1"})
        self.assertEqual(plan["id"], cleanup.build_plan(s, ids)["id"], "the plan id is stable")

        # apply() always plans over every B1 lesson of the database; the test database holds only this fixture's lesson plus other tests' leftovers,
        # so the test applies through the same building blocks with the fixture's lesson only
        with tempfile.TemporaryDirectory() as tmp:
            orig = cleanup.b1_lessons
            cleanup.b1_lessons = lambda db, lesson_ids=None: orig(db, ids)
            try:
                with self.assertRaises(SystemExit):
                    cleanup.apply(s, "wrong-plan", Path(tmp))
                self.assertEqual(s.scalar(select(Reading.id).where(Reading.id == old_reading.id)), old_reading.id, "a wrong plan id writes nothing")
                cleanup.apply(s, plan["id"], Path(tmp))
            finally:
                cleanup.b1_lessons = orig
            gone = [json.loads(line) for line in (Path(tmp) / "deleted.jsonl").read_text(encoding="utf-8").splitlines()]
            kept = [json.loads(line) for line in (Path(tmp) / "archived.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({g["content_id"] for g in gone}, {"vizu-b1-lesen-1", "vizu-b1-schreiben-1", "vizu-b1-w-1"})
        self.assertEqual([k["content_id"] for k in kept], ["vizu-b1-w-2"])

        s.expire_all()
        self.assertIsNone(s.get(Reading, old_reading.id))
        self.assertIsNone(s.get(Writing, old_writing.id))
        self.assertIsNone(s.get(Vocabulary, word_free.id))
        self.assertIsNotNone(s.get(Writing, book_writing.id))
        self.assertEqual(s.get(Writing, book_writing.id).content_id, "b1b-L01-s1")
        self.assertTrue(s.get(Writing, manual.id).is_published)
        used = s.get(Vocabulary, word_used.id)
        self.assertFalse(used.is_published)
        self.assertTrue(used.content_id.startswith("archiv-") and used.content_id.endswith("vizu-b1-w-2"))
        self.assertEqual(s.scalar(select(VocabularyUserWord.learned).where(VocabularyUserWord.vocabulary_id == word_used.id)), True,
                         "the student's record stays attached")
        again = cleanup.build_plan(s, ids)
        self.assertEqual((len(again["delete"]), len(again["keep"])), (0, 0), "a second plan finds nothing left")


if __name__ == "__main__":
    unittest.main()
