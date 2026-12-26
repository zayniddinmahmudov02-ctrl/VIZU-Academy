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

    def test_every_lesson_keys_match_its_graded_cells(self):
        """Lessons 1-3: a graded cell (richtig / falsch, gap, a / b / c) has a key and a key has a cell; free text cells have none; nothing
        of the keys is in the student layout; the Wiederholung 1 of lesson 3 is part of lesson 3 (its own closed section)."""
        from app.services import b1_book

        for number in range(1, 21):
            data = b1_book.layout(number)
            self.assertIsNotNone(data, number)
            self.assertNotIn('"accept"', json.dumps(data, ensure_ascii=False))
            graded: set[str] = set()
            texts: set[str] = set()

            def walk(node):
                if isinstance(node, dict):
                    if node.get("type") in ("gap", "tf", "choice") and "id" in node:
                        graded.add(node["id"])
                    elif node.get("type") == "text" and "id" in node:
                        texts.add(node["id"])
                    for v in node.values():
                        walk(v)
                elif isinstance(node, list):
                    for v in node:
                        walk(v)

            walk(data["sections"])
            keyed = b1_book.keys(number)
            self.assertEqual(set(keyed["answers"]), graded, number)
            self.assertFalse(texts & set(keyed["answers"]), number)
            for cid, item in keyed["answers"].items():
                self.assertTrue(item["accept"], cid)
                self.assertIn(item["section"], keyed["sections"], cid)
                self.assertIn(keyed["sections"][item["section"]]["status"], ("confirmed", "unconfirmed"))
            # a section is only confirmed when it is complete: a free "notes" box means some keys have no cell, and a closed section would then be
            # graded on the few cells that exist (100 % for 7 of 22 tasks)
            for sec, info in keyed["sections"].items():
                if info.get("status") == "confirmed":
                    blocks: list[dict] = []

                    def collect(node):
                        if isinstance(node, dict):
                            blocks.append(node)
                            for v in node.values():
                                collect(v)
                        elif isinstance(node, list):
                            for v in node:
                                collect(v)

                    collect(data["sections"].get(sec, []))
                    # a "keyless" box belongs to an exercise the answer key has no solution for (crossword, "mark the words")
                    self.assertFalse([b for b in blocks if b.get("type") == "notes" and not b.get("keyless")], f"lesson {number} {sec}: confirmed but has a notes box")
        d3 = b1_book.layout(3)
        self.assertIn("wiederholung", d3["sections"])
        # a Wiederholung task is not one of the lesson's own tasks (Mein Weg counts b1b-L03-... only)
        self.assertEqual(b1_book.task_content_id(3, "w1_s"), "b1b-W01-s")
        self.assertEqual(b1_book.task_content_id(3, "s1"), "b1b-L03-s1")
        self.assertEqual(b1_book.task_ids(d3)["w1_p"], "speaking")
        self.assertEqual(b1_book.layout_audio(d3), {"B1-03.1-2-3.mp3", "B1-T1.mp3"})

    def test_pages_and_audio_of_lesson_1(self):
        from app.services import b1_book

        data = b1_book.layout(1)
        # pages that are only cut up (Schreiben 19 / 20, they also hold the Musterlösung) and the Musterlösung pages are never served whole
        self.assertEqual(b1_book.layout_pages(data), set(range(4, 26)) - {19, 20, 22, 24})
        self.assertEqual(b1_book.model_pages(data), {22: {"p1"}, 24: {"p2"}})
        crops = b1_book.crop_specs(data)
        self.assertEqual({k: v for k, v in crops.items() if k[0] == 19}, {(19, 30, 192, 1696, 178): None, (19, 40, 378, 722, 720): None, (19, 778, 378, 932, 720): "s1"})
        self.assertEqual(b1_book.task_ids(data), {"f1": "speaking_frage", "s1": "writing", "s2": "writing", "p1": "speaking", "p2": "speaking", "gram": "writing"})
        self.assertEqual(b1_book.layout_audio(data), {"B1-01.1.mp3", "B1-01.2-3.mp3"})

    def test_b2_lessons_keys_match_their_graded_cells(self):
        """B2 (30 lessons): every graded cell has a key and the other way round, the layout holds no answers, audio names are B2 names."""
        from app.services import b1_book
        from app.services.b1_book import answers as book_answers

        for number in range(1, 31):
            data = b1_book.layout(number, "B2")
            keyed = b1_book.keys(number, "B2")
            self.assertEqual((data["level"], data["lesson"]), ("B2", number))
            self.assertNotIn('"accept"', json.dumps(data, ensure_ascii=False))
            graded = {cid for sec in data["sections"] for cid in book_answers.graded_ids(data, sec)}
            self.assertEqual(set(keyed["answers"]), graded, number)
            self.assertTrue(all(keyed["answers"][cid]["accept"] for cid in graded), number)
            for name in b1_book.layout_audio(data):
                self.assertIsNotNone(b1_book.audio_file(name, "B2"), name)
                self.assertIsNone(b1_book.audio_file(name, "B1"), name)
            self.assertLessEqual({"f1", "s1", "s2", "p1", "p2"}, set(b1_book.task_ids(data)), number)
        # a Wiederholung follows lessons 3, 6, ... 30
        self.assertEqual([n for n in range(1, 31) if "wiederholung" in b1_book.layout(n, "B2")["sections"]], list(range(3, 31, 3)))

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
        for level in ("A1", "C1", "B1"):
            course = Course(language_id=lang.id, level=level, title=f"{level} b1book {tag}", order_index=1, is_active=True)
            s.add(course)
            s.flush()
            module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
            s.add(module)
            s.flush()
            number = 40 if level == "C1" else 1  # every level has a book now: lesson 40 is one without book pages
            cls.lessons[level] = Lesson(module_id=module.id, number=number, title="L1", duration=10, is_published=True)
            s.add(cls.lessons[level])
            if level == "B1":
                cls.lessons["B1-3"] = Lesson(module_id=module.id, number=3, title="L3", duration=10, is_published=True)
                s.add(cls.lessons["B1-3"])
        s.commit()
        cls.extra_users = []
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        (root / "pages").mkdir()
        (root / "audio").mkdir()
        from PIL import Image

        for n in (19, 22):
            Image.new("RGB", (1754, 1240), (200, 220, 240)).save(root / "pages" / f"{n:03d}.webp", "WEBP")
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
        s.execute(delete(User).where(User.id.in_([cls.student.id, *cls.extra_users])))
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
        self.assertEqual(self.client.get(self.url("C1", "layout")).status_code, 404)  # no book pages for this lesson
        a1 = self.client.get(self.url("A1", "layout"))
        self.assertEqual((a1.status_code, a1.json()["level"]), (200, "A1"), a1.text)
        self.assertNotIn('"accept"', a1.text)

    def test_03_pages_only_of_this_lesson_private_cache(self):
        self.as_(self.student)
        ok = self.client.get(self.url("B1", "pages/5"))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.headers["content-type"], "image/webp")
        self.assertIn("private", ok.headers["cache-control"])
        self.assertEqual(self.client.get(self.url("B1", "pages/30")).status_code, 404)  # lesson 2's page
        self.assertEqual(self.client.get(self.url("B1", "pages/6")).status_code, 404)  # in the layout, file not rendered
        self.assertEqual(self.client.get(self.url("C1", "pages/5")).status_code, 404)

    def test_04_audio_whitelist_and_no_store(self):
        self.as_(self.student)
        ok = self.client.get(self.url("B1", "audio/B1-01.1.mp3"))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.headers["cache-control"], "private, no-store")
        self.assertEqual(self.client.get(self.url("B1", "audio/B1-02.3.mp3")).status_code, 404)  # not in this lesson
        self.assertEqual(self.client.get(self.url("B1", "audio/..%2Fx.mp3")).status_code, 404)


    # ---------- answers, hand-in, Musterlösung gating ----------
    def _user(self, name):
        from app.models.user import User

        u = User(email=f"b1b-{name}-{self.tag}@test.local", username=f"b1b_{name}_{self.tag}", password_hash="x", is_active=True, is_verified=True,
                 is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", first_name=name, last_name="Tester")
        self.sess.add(u)
        self.sess.commit()
        self.extra_users.append(u.id)
        return u

    def test_05_answers_are_saved_per_student_and_validated(self):
        other = self._user("o")
        self.as_(self.student)
        r = self.client.put(self.url("B1", "answers"), json={"answers": {"a1": "R", "b1": "Weil", "learn": "1", "s1": "Liebe Anna"}})
        self.assertEqual(r.status_code, 200, r.text)
        state = self.client.get(self.url("B1", "state")).json()
        self.assertEqual(state["answers"], {"a1": "R", "b1": "Weil", "learn": "1", "s1": "Liebe Anna"})
        self.assertEqual(self.client.put(self.url("B1", "answers"), json={"answers": {"nope": "x"}}).status_code, 422)
        self.assertEqual(self.client.put(self.url("B1", "answers"), json={"answers": {"a1": "x" * 5000}}).status_code, 422)
        self.assertEqual(self.client.put(self.url("B1", "answers"), json={"answers": {"a1": "R"}, "other": 1}).status_code, 422)
        self.as_(other)  # IDOR: another student sees none of it
        self.assertEqual(self.client.get(self.url("B1", "state")).json()["answers"], {})
        self.assertEqual(self.client.get(self.url("C1", "state")).status_code, 404)

    def test_06_closed_section_is_graded_on_the_server_but_hidden_until_the_key_is_confirmed(self):
        from unittest import mock

        from app.services import b1_book

        unconfirmed = {**b1_book.keys(1), "sections": {"lesen": {"status": "unconfirmed"}, "hoeren": {"status": "unconfirmed"}}}
        with mock.patch.object(b1_book, "keys", return_value=unconfirmed):
            user = self._user("c")
            self.as_(user)
            self.client.put(self.url("B1", "answers"), json={"answers": {"a1": "R", "a2": "F", "a3": "F", "a4": "F", "a5": "R", "b1": " weil "}})
            r = self.client.post(self.url("B1", "submit/lesen"))
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json(), {"submitted": True, "graded": False, "total": 21})  # no right / wrong while the key is unconfirmed
            self.assertNotIn("cells", self.client.get(self.url("B1", "state")).text)
            # locked after the hand-in
            self.client.put(self.url("B1", "answers"), json={"answers": {"a2": "R"}})
            self.assertEqual(self.client.get(self.url("B1", "state")).json()["answers"]["a2"], "F")
        confirmed = {**b1_book.keys(1), "sections": {"lesen": {"status": "confirmed"}, "hoeren": {"status": "unconfirmed"}}}
        with mock.patch.object(b1_book, "keys", return_value=confirmed):
            st = self.client.get(self.url("B1", "state")).json()["closed"]["lesen"]
            self.assertTrue(st["graded"])
            self.assertEqual((st["correct"], st["total"]), (5, 21))  # a1, a3, a4, a5 and b1 (" weil " = Weil, case and spaces ignored) right, a2 wrong
            self.assertFalse(st["cells"]["a2"])
            self.assertTrue(st["cells"]["a1"])
        self.assertEqual(self.client.post(self.url("B1", "submit/schreiben")).status_code, 404)

    def test_07_musterloesung_only_after_the_hand_in(self):
        from datetime import datetime, timezone

        from app.models.speaking import Speaking
        from app.models.student_speaking import StudentSpeaking
        from app.models.student_writing import StudentWriting
        from app.models.writing import Writing

        user = self._user("m")
        lid = self.lessons["B1"].id
        w = Writing(lesson_id=lid, title="Schreiben 1", instruction="x", is_published=True, content_id="b1b-L01-s1")
        sp = Speaking(lesson_id=lid, title="Sprechen 1", topic="t", instruction="x", is_published=True, content_id="b1b-L01-p1")
        self.sess.add_all([w, sp])
        self.sess.commit()
        self.as_(user)
        model_crop = "crops/19/778/378/932/720"
        task_crop = "crops/19/40/378/722/720"
        self.assertEqual(self.client.get(self.url("B1", task_crop)).status_code, 200)  # the task text is public
        self.assertEqual(self.client.get(self.url("B1", "pages/19")).status_code, 404)  # a cut-only page is never served whole
        self.assertEqual(self.client.get(self.url("B1", "crops/19/0/0/1754/1240")).status_code, 404)  # nor cut freely
        self.assertEqual(self.client.get(self.url("B1", model_crop)).status_code, 404)
        self.assertEqual(self.client.get(self.url("B1", "pages/22")).status_code, 404)
        tasks = self.client.get(self.url("B1", "state")).json()["tasks"]
        self.assertEqual({k: v["submitted"] for k, v in tasks.items()}, {"s1": False, "p1": False})
        # a draft is not a hand-in
        draft = StudentWriting(user_id=user.id, writing_id=w.id, answer_text="x", status="DRAFT")
        self.sess.add(draft)
        self.sess.commit()
        self.assertEqual(self.client.get(self.url("B1", model_crop)).status_code, 404)
        draft.submitted_at = datetime.now(timezone.utc)
        self.sess.add(StudentSpeaking(user_id=user.id, speaking_id=sp.id, submitted_at=datetime.now(timezone.utc)))
        self.sess.commit()
        ok = self.client.get(self.url("B1", model_crop))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.headers["cache-control"], "private, no-store")
        self.assertEqual(self.client.get(self.url("B1", "pages/22")).status_code, 200)
        self.assertEqual(self.client.get(self.url("B1", "pages/24")).status_code, 404)  # p2 not handed in
        # somebody else still gets nothing
        self.as_(self.student)
        self.assertEqual(self.client.get(self.url("B1", model_crop)).status_code, 404)

    def test_08_weg_result_of_a_book_lesson(self):
        from app.services.lms import weg

        from unittest import mock

        from app.services import b1_book

        unconfirmed = {**b1_book.keys(1), "sections": {"lesen": {"status": "unconfirmed"}, "hoeren": {"status": "unconfirmed"}}}
        with mock.patch.object(b1_book, "keys", return_value=unconfirmed):
            user = self._user("w")
            self.as_(user)
            res = lambda: {s["key"]: s for s in weg.lesson_result(self.sess, user.id, self.lessons["B1"].id)["sections"]}  # noqa: E731
            self.assertEqual(res()["wortschatz"]["points"], 0)
            self.client.put(self.url("B1", "answers"), json={"answers": {"learn": "1", "a1": "R"}})
            self.client.post(self.url("B1", "submit/lesen"))
            sec = res()
            self.assertEqual((sec["wortschatz"]["points"], sec["wortschatz"]["max"]), (10.0, 10))
            self.assertEqual(sec["lesen"]["status"], "pending_teacher")  # key unconfirmed: the teacher / owner decides, never an automatic 0
            self.assertEqual(sec["lesen"]["points"], 0)
            self.assertFalse(sec["grammatik"]["available"])  # no task row yet: nothing to grade
            from app.models.writing import Writing

            self.sess.add(Writing(lesson_id=self.lessons["B1"].id, title="Grammatik", instruction="x", is_published=True, competency="GRAMMATIK", content_id="b1b-L01-gram"))
            self.sess.commit()
            gram = res()["grammatik"]  # the grammar sentences are teacher work (a written hand-in)
            self.assertEqual((gram["available"], gram["status"]), (True, "not_started"))

    def test_09_closed_grammatik_choice_and_wiederholung_of_lesson_3(self):
        from unittest import mock

        from app.services import b1_book
        from app.services.lms import weg

        user = self._user("g3")
        self.as_(user)
        keys = b1_book.keys(3)["answers"]
        grammar = [cid for cid, k in keys.items() if k["section"] == "grammatik"]
        repeat = [cid for cid, k in keys.items() if k["section"] == "wiederholung"]
        self.assertEqual((len(grammar), len(repeat)), (32, 25))  # Wortschatz translations are free text cells (no key)
        # lesson 3 Grammatik = closed gaps (graded like Lesen); lesson 2 Grammatik = free sentences (teacher work): no closed hand-in there
        self.client.put(self.url("B1-3", "answers"), json={"answers": {grammar[0]: "zu reisen", grammar[1]: "machen", "w1_65_1": "a", "w1_65_2": "c"}})
        r = self.client.post(self.url("B1-3", "submit/grammatik"))
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual({k: r.json()[k] for k in ("submitted", "graded", "total", "correct")}, {"submitted": True, "graded": True, "total": 32, "correct": 1})  # lesson 3 Grammatik key is confirmed
        self.client.put(self.url("B1-3", "answers"), json={"answers": {grammar[0]: "x"}})  # locked after the hand-in
        self.assertEqual(self.client.get(self.url("B1-3", "state")).json()["answers"][grammar[0]], "zu reisen")
        r = self.client.post(self.url("B1-3", "submit/wiederholung"))
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["total"], 25)
        confirmed = {**b1_book.keys(3), "sections": {"grammatik": {"status": "confirmed"}, "wiederholung": {"status": "confirmed"}}}
        with mock.patch.object(b1_book, "keys", return_value=confirmed):
            st = self.client.get(self.url("B1-3", "state")).json()["closed"]
            self.assertEqual((st["grammatik"]["correct"], st["grammatik"]["total"]), (1, 32))  # "machen" is not "zu machen"
            self.assertEqual(st["wiederholung"]["correct"], 1)  # 1a right, 2c wrong (key b)
            self.assertTrue(st["wiederholung"]["cells"]["w1_65_1"])
            self.assertFalse(st["wiederholung"]["cells"]["w1_65_2"])
            res = {s["key"]: s for s in weg.lesson_result(self.sess, user.id, self.lessons["B1-3"].id)["sections"]}
            self.assertEqual(res["grammatik"]["status"], "completed")  # the closed grammar is graded by the server like Lesen
            self.assertNotIn("wiederholung", res)  # the Wiederholung carries no points
        self.assertEqual(self.client.post(self.url("B1-3", "submit/lesen")).status_code, 200)
        self.as_(user)
        self.assertEqual(self.client.put(self.url("B1-3", "answers"), json={"answers": {"p51_1": "d", "w1_66_d1": "Ich mache Sport, um gesund zu bleiben."}}).status_code, 200)
        self.assertEqual(self.client.put(self.url("B1-3", "answers"), json={"answers": {"g99_1": "x"}}).status_code, 422)

if __name__ == "__main__":
    unittest.main()


def test_12_option_cells_carry_their_printed_wording():
    from app.services import b1_book

    for n in range(1, 21):
        data = b1_book.layout(n)
        for name in data["sections"]:
            def visit(block, _m):
                for cell in block.get("cells", []) if block.get("type") == "page" else []:
                    if cell["type"] in ("tf", "choice"):
                        assert set(cell["labels"]) == set(cell["options"]), (n, cell["id"])
            b1_book._walk(data["sections"][name], visit)


def test_13_every_ai_checked_task_has_its_task_text():
    from app.scripts.b1_book_tasks import ai_instructions
    from app.services import b1_book

    for n in range(1, 21):
        for task in b1_book.task_ids(b1_book.layout(n)):
            assert ai_instructions(n, task, task), (n, task)


def test_14_a1_a2_and_c1_books_are_complete_and_consistent():
    """A1 / A2 (14 lessons each) and C1 (22): keys cover exactly the graded cells, the student layout has no key, every option has its wording, every
    page / audio name is inside the lesson's own level, a confirmed section has no unchecked box and every hand-in task has its task text."""
    from app.scripts.b1_book_tasks import ai_instructions
    from app.services import b1_book

    for level, count in (("A1", 14), ("A2", 14), ("C1", 22)):
        for n in range(1, count + 1):
            data = b1_book.layout(n, level)
            assert data and data["level"] == level and data["lesson"] == n, (level, n)
            assert '"accept"' not in json.dumps(data, ensure_ascii=False)
            graded: set[str] = set()
            ids: list[str] = []
            for name, items in data["sections"].items():
                def visit(block, _m):
                    if block.get("type") == "audio":
                        assert block["file"].startswith(level + "-") and b1_book.AUDIO_NAME.fullmatch(block["file"]), (level, n, block["file"])
                    for cell in block.get("cells", []) if block.get("type") == "page" else []:
                        ids.append(cell["id"])
                        if cell["type"] in ("tf", "gap", "choice"):
                            graded.add(cell["id"])
                        if cell["type"] in ("tf", "choice"):
                            assert set(cell["labels"]) == set(cell["options"]), (level, n, cell["id"])
                    for item in block.get("items", []) if block.get("type") == "quiz" else []:  # added questions (lektionNN.extra.json)
                        ids.append(item["id"])
                        graded.add(item["id"])
                        assert item["type"] in ("tf", "gap", "choice") and item["text"], (level, n, item["id"])
                        assert (item["type"] == "gap") == (item["text"].count("___") == 1), (level, n, item["id"])
                b1_book._walk(items, visit)
            assert len(ids) == len(set(ids)), (level, n)
            keyed = b1_book.keys(n, level)
            assert set(keyed["answers"]) == graded, (level, n, set(keyed["answers"]) ^ graded)
            for cid, item in keyed["answers"].items():
                assert item["accept"] and item["section"] in keyed["sections"], (level, n, cid)
                cell = next_cell(data, cid)
                options = ["R", "F"] if cell["type"] == "tf" else cell.get("options")
                if options:
                    assert set(item["accept"]) <= set(options), (level, n, cid, item["accept"])
            for task in b1_book.task_ids(data):
                assert ai_instructions(n, task, task, level), (level, n, task)


def next_cell(data, cid):
    from app.services import b1_book

    found: list[dict] = []
    for items in data["sections"].values():
        b1_book._walk(items, lambda block, _m: found.extend(
            c for c in block.get("cells" if block["type"] == "page" else "items", []) if c["id"] == cid) if block.get("type") in ("page", "quiz") else None)
    return found[0]


def test_15_c1_wiederholung_transforms_are_a_written_hand_in_after_every_third_lesson():
    """C1: tests after lessons 3, 6 … 21 and the closing one on lesson 22; their free transforms are one AI-checked writing task each."""
    from app.scripts.b1_book_tasks import _titles
    from app.services import b1_book

    units = {3: 1, 6: 2, 9: 3, 12: 4, 15: 5, 18: 6, 21: 7, 22: 8}
    for n in range(1, 23):
        data = b1_book.layout(n, "C1")
        tasks = b1_book.task_ids(data)
        assert {"f1", "s1", "s2", "p1", "p2", "gram"} <= set(tasks), n
        assert ("wiederholung" in data["sections"]) == (n in units), n
        if n in units:
            task = f"w{units[n]}_s"
            assert tasks[task] == "writing" and b1_book.task_content_id(n, task, "C1") == f"c1b-W0{units[n]}-s", n
            assert _titles(data)[task] == f"Wiederholung {units[n]} · Umformen", n
        assert b1_book.layout_audio(data) == {f"C1-{n:02d}.1.mp3", f"C1-{n:02d}.2.mp3"}, n

