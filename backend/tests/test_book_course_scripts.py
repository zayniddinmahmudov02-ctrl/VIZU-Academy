"""`book_lesson_titles` (titles of the new books) and `lesson_video_replace` (one lesson video's file): plan / apply, nothing deleted.
Database tests (VIZU_WB_TEST_DB_URL, migrated to head); the level lookup is replaced by the test's own lessons, because a long-lived test
database holds several courses per level."""

import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


@unittest.skipUnless(DB_URL, "needs VIZU_WB_TEST_DB_URL")
class TestBookCourseScripts(unittest.TestCase):
    def setUp(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module

        self.engine = create_engine(DB_URL)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()
        self.tag = uuid.uuid4().hex[:6]
        lang = Language(code=f"c{self.tag}", locale=f"c-{self.tag}", name=f"Scripts {self.tag}")
        self.db.add(lang)
        self.db.flush()
        course = Course(language_id=lang.id, level="B1", title=f"B1 scripts {self.tag}", order_index=1, is_active=True)
        self.db.add(course)
        self.db.flush()
        module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
        self.db.add(module)
        self.db.flush()
        self.lessons = {n: Lesson(module_id=module.id, number=n, title=f"L{n}", duration=10, is_published=True) for n in (6, 7)}
        self.db.add_all(self.lessons.values())
        self.db.commit()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        from sqlalchemy import delete

        from app.models.language import Language

        self.db.rollback()
        self.db.execute(delete(Language).where(Language.code == f"c{self.tag}"))
        self.db.commit()
        self.db.close()
        self.engine.dispose()
        self.tmp.cleanup()

    def _video(self, number: int, content: bytes):
        from app.models.video import Video

        key = f"videos/{self.lessons[number].id}/{uuid.uuid4().hex}.mp4"
        path = self.root / "store" / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        video = Video(lesson_id=self.lessons[number].id, title=f"{number}-dars", storage_key=key, duration_seconds=100, order_index=1, is_published=True)
        self.db.add(video)
        self.db.commit()
        return video, path

    def test_video_replace_keeps_the_row_moves_the_old_file_and_refuses_copies(self):
        from app.core.storage.protected_local import ProtectedVideoStorage
        from app.scripts import lesson_video_replace as script

        video, old = self._video(6, b"the-seventh-lesson")  # the wrong copy, like production
        other, other_path = self._video(7, b"the-seventh-lesson")
        source = self.root / "6-dars.mp4"
        with mock.patch.object(ProtectedVideoStorage, "ROOT", self.root / "store"), \
             mock.patch.object(script, "_lesson", lambda db, level, n: self.lessons.get(n)), \
             mock.patch.object(script, "_duration", lambda p: 1527):
            source.write_bytes(b"the-seventh-lesson")
            with self.assertRaises(SystemExit):
                script.build_plan(self.db, "B1", 6, source)  # identical to what is there already
            source.write_bytes(b"the-sixth-lesson!!")  # same size as the others, different content
            plan = script.build_plan(self.db, "B1", 6, source)
            self.assertEqual(script.build_plan(self.db, "B1", 6, source)["id"], plan["id"])
            video_id, old_key = video.id, video.storage_key
            new_key = script.apply(self.db, plan, self.root / "backup")

        self.db.refresh(video)
        self.assertEqual((video.id, video.storage_key, video.duration_seconds), (video_id, new_key, 1527))
        self.assertNotEqual(new_key, old_key)
        self.assertEqual((self.root / "store" / new_key).read_bytes(), b"the-sixth-lesson!!")
        self.assertFalse(old.exists())
        self.assertEqual((self.root / "backup" / f"{video_id}-{old.name}").read_bytes(), b"the-seventh-lesson")
        self.assertEqual(other_path.read_bytes(), b"the-seventh-lesson")  # the other lesson is untouched

    def test_titles_change_only_from_the_listed_old_value_and_can_be_reversed(self):
        from app.scripts import book_lesson_titles as script

        six, seven = self.lessons[6], self.lessons[7]
        six.title, seven.title = "Alt", "Im Admin geändert"
        self.db.commit()
        changes = [("B1", 6, "title", "Alt", "Neu"), ("B1", 7, "title", "Alt", "Neu")]
        with mock.patch.object(script, "CHANGES", changes), mock.patch.object(script, "_lessons", lambda db, level: self.lessons):
            plan = script.build_plan(self.db)
            self.assertEqual([(t["number"], t["new"]) for t in plan["todo"]], [(6, "Neu")])
            self.assertEqual([o["number"] for o in plan["other"]], [7])
            script.apply(self.db, plan)
            self.assertEqual((six.title, seven.title), ("Neu", "Im Admin geändert"))
            self.assertEqual(len(script.build_plan(self.db)["todo"]), 0)
            script.apply(self.db, script.build_plan(self.db, reverse=True))
            self.assertEqual(six.title, "Alt")

    def test_c1_titles_are_the_ones_of_the_book_pages_and_can_be_planned_alone(self):
        from app.scripts import book_lesson_titles as script
        from app.services import b1_book

        self.assertEqual([title for _, title, _ in script.C1_BOOK], [b1_book.layout(n, "C1")["title"] for n in range(1, 23)])
        rows = [c for c in script.CHANGES if c[0] == "C1"]
        self.assertEqual((len(rows), {c[2] for c in rows}), (44, {"title", "description"}))
        with mock.patch.object(script, "_lessons", lambda db, level: self.lessons):
            plan = script.build_plan(self.db, only="C1")
        self.assertEqual({r["level"] for part in ("todo", "done", "other") for r in plan[part]}, {"C1"})


if __name__ == "__main__":
    unittest.main()
