"""B1 book-page lessons: the layout file has no answer keys, only the lesson's own pages / audio are served, and the endpoints are
access-checked. The service tests need no database; the endpoint tests (VIZU_WB_TEST_DB_URL, DATABASE_NAME the same, migrated to head)
replace `require_lesson_access` by the signed-in student because the access rule has its own tests."""

import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestB1BookService(unittest.TestCase):
    def test_layout_has_no_answers_and_matches_the_keys(self):
        from app.services import b1_book

        data = b1_book.layout(1)
        self.assertIsNotNone(data)
        text = json.dumps(data, ensure_ascii=False)
        for forbidden in ("data-a", '"accept"', '"answers"', "Verspätung", "Viertelliter"):
            self.assertNotIn(forbidden, text)
        keyed = b1_book.keys(1)["answers"]
        cell_ids = set()

        def walk(node):
            if isinstance(node, dict):
                if node.get("type") in ("gap", "tf") and "id" in node:
                    cell_ids.add(node["id"])
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(data["sections"])
        self.assertEqual(set(keyed), cell_ids, "every Lesen / Hören cell has a key and vice versa")

    def test_pages_and_audio_of_lesson_1(self):
        from app.services import b1_book

        data = b1_book.layout(1)
        self.assertEqual(b1_book.layout_pages(data), set(range(4, 26)))
        self.assertEqual(b1_book.layout_audio(data), {"B1-01.1.mp3", "B1-01.2-3.mp3"})

    def test_audio_names_cannot_leave_the_folder(self):
        from app.services import b1_book

        for bad in ("../secret.mp3", "B1-01.1.wav", "B1-..\\x.mp3", "/etc/passwd", "B1-01.1.mp3/x"):
            self.assertIsNone(b1_book.audio_file(bad), bad)
        self.assertIsNotNone(b1_book.audio_file("B1-01.2-3.mp3"))


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestB1BookEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.main import app
        from app.models.course import Course
        from app.models.language import Language
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.user import User

        cls.app, cls.client = app, TestClient(app)
        cls.engine = create_engine(DB_URL)
        cls.sess = sessionmaker(bind=cls.engine, expire_on_commit=False)()
        s, tag = cls.sess, uuid.uuid4().hex[:6]
        cls.tag = tag
        cls.student = User(email=f"b1b-{tag}@test.local", username=f"b1b_{tag}", password_hash="x", is_active=True, is_verified=True,
                           is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", first_name="b", last_name="Tester")
        s.add(cls.student)
        lang = Language(code=f"b{tag}", locale=f"b-{tag}", name=f"B1book {tag}")
        s.add(lang)
        s.flush()
        cls.lessons = {}
        for level in ("A1", "B1"):
            course = Course(language_id=lang.id, level=level, title=f"{level} b1book {tag}", order_index=1, is_active=True)
            s.add(course)
            s.flush()
            module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
            s.add(module)
            s.flush()
            cls.lessons[level] = Lesson(module_id=module.id, number=1, title="L1", duration=10, is_published=True)
            s.add(cls.lessons[level])
        s.commit()
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        (root / "pages").mkdir()
        (root / "audio").mkdir()
        (root / "pages" / "005.webp").write_bytes(b"RIFFxxxxWEBPpage5")
        (root / "pages" / "030.webp").write_bytes(b"RIFFxxxxWEBPpage30")  # a page of another lesson
        (root / "audio" / "B1-01.1.mp3").write_bytes(b"ID3audio")
        from app.services import b1_book

        cls.orig_root, b1_book.STORAGE_ROOT = b1_book.STORAGE_ROOT, root

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.api.dependencies.progress import require_lesson_access
        from app.models.language import Language
        from app.models.user import User
        from app.services import b1_book

        b1_book.STORAGE_ROOT = cls.orig_root
        cls.app.dependency_overrides.pop(require_lesson_access, None)
        s = cls.sess
        s.rollback()
        s.execute(delete(Language).where(Language.code == f"b{cls.tag}"))
        s.execute(delete(User).where(User.id == cls.student.id))
        s.commit()
        s.close()
        cls.engine.dispose()
        cls.tmp.cleanup()

    def as_(self, user):
        from app.api.dependencies.progress import require_lesson_access

        if user is None:
            self.app.dependency_overrides.pop(require_lesson_access, None)
        else:
            self.app.dependency_overrides[require_lesson_access] = lambda: user

    def url(self, level, tail):
        return f"/api/v1/b1-book/{self.lessons[level].id}/{tail}"

    def test_01_anonymous_gets_401(self):
        self.as_(None)
        for tail in ("layout", "pages/5", "audio/B1-01.1.mp3"):
            self.assertEqual(self.client.get(self.url("B1", tail)).status_code, 401, tail)

    def test_02_layout_only_for_a_b1_lesson_and_without_keys(self):
        self.as_(self.student)
        r = self.client.get(self.url("B1", "layout"))
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["lesson"], 1)
        self.assertNotIn("accept", r.text)
        self.assertEqual(self.client.get(self.url("A1", "layout")).status_code, 404)

    def test_03_pages_only_of_this_lesson_private_cache(self):
        self.as_(self.student)
        ok = self.client.get(self.url("B1", "pages/5"))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.headers["content-type"], "image/webp")
        self.assertIn("private", ok.headers["cache-control"])
        self.assertEqual(self.client.get(self.url("B1", "pages/30")).status_code, 404)  # lesson 2's page
        self.assertEqual(self.client.get(self.url("B1", "pages/6")).status_code, 404)  # in the layout, file not rendered
        self.assertEqual(self.client.get(self.url("A1", "pages/5")).status_code, 404)

    def test_04_audio_whitelist_and_no_store(self):
        self.as_(self.student)
        ok = self.client.get(self.url("B1", "audio/B1-01.1.mp3"))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.headers["cache-control"], "private, no-store")
        self.assertEqual(self.client.get(self.url("B1", "audio/B1-02.3.mp3")).status_code, 404)  # not in this lesson
        self.assertEqual(self.client.get(self.url("B1", "audio/..%2Fx.mp3")).status_code, 404)


if __name__ == "__main__":
    unittest.main()
