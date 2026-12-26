"""Wortschatz tests of the book lessons (app/data/wortschatz, services/lesson_skills/book_wortschatz.py, app/scripts/book_wortschatz_tests.py) and
the questions added to A1 book sections without a task of their own (app/data/a1_pages/lektionNN.extra.json).

The service tests need no database. The last class (VIZU_WB_TEST_DB_URL, DATABASE_NAME the same, migrated to head) creates the sets, then takes
them as a student: no answer key in the view, server grading, the Mein-Weg Wortschatz points."""

import json
import os
import unittest
import uuid
from types import SimpleNamespace
from unittest import mock

from app.services import b1_book
from app.services.b1_book import answers as book_answers
from app.services.lesson_skills import admin as skill_admin
from app.services.lesson_skills import book_wortschatz, skill_tests

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
LESSONS = {"A1": 14, "A2": 14, "B1": 20, "B2": 30, "C1": 22}
ADDED = {1: ("grammatik", "lesen", "hoeren"), 3: ("lesen", "hoeren"), 4: ("lesen",), 7: ("lesen",), 8: ("lesen",), 12: ("lesen",), 13: ("lesen",), 14: ("lesen",)}


def fake(question: dict, i: int):
    """A validated question as the ORM row the grading and the student view read."""
    options = [SimpleNamespace(id=f"q{i}o{n}", option_text=o["text"], is_correct=o["is_correct"], order_index=n, created_at=0)
               for n, o in enumerate(question["options"], start=1)]
    return SimpleNamespace(id=f"q{i}", options=options, **{k: question[k] for k in ("question", "question_type", "points", "explanation", "config")})


def right_answer(q):
    if q.question_type == "MATCHING":
        return dict(q.config["pairs"])
    if q.question_type == "GAP_FILL":
        return {gid: gap["accepted"][0] for gid, gap in q.config["gaps"].items()}
    if q.question_type in ("WORD_ORDER", "SHORT_ANSWER"):
        return q.config["accepted"][0]
    return str(next(o.id for o in q.options if o.is_correct))


class TestWortschatzData(unittest.TestCase):
    def test_every_lesson_has_sets_that_validate_and_grade(self):
        for level, count in LESSONS.items():
            self.assertEqual(sorted(book_wortschatz.lessons(level)), list(range(1, count + 1)), level)
            for number in range(1, count + 1):
                built = book_wortschatz.build(level, number)
                keys = [s["key"] for s in built]
                self.assertTrue({"bedeutung", "zuordnung", "lueckentext", "satzbau"} <= set(keys), (level, number, keys))
                for s in built:
                    rows = [fake(q, i) for i, q in enumerate(skill_admin.validate_questions(s["questions"]))]
                    public = json.dumps([skill_tests.public_question(r) for r in rows], default=str, ensure_ascii=False)
                    for secret in ('"accepted"', '"pairs"', '"is_correct"', '"explanation"'):
                        self.assertNotIn(secret, public, (level, number, s["key"]))
                    clean = skill_tests.clean_answers(rows, {r.id: right_answer(r) for r in rows})
                    self.assertEqual(skill_tests.grade(rows, clean)["score"], 100, (level, number, s["key"]))
                    self.assertEqual(skill_tests.grade(rows, {})["score"], 0)

    def test_every_word_asked_is_one_of_that_lesson(self):
        for level, count in LESSONS.items():
            for number in range(1, count + 1):
                data = book_wortschatz.lessons(level)[number]
                built = {s["key"]: s["questions"] for s in book_wortschatz.build(level, number)}
                labels = {book_wortschatz._label(w) for w in data["words"]}
                forms = {f for w in data["words"] for f in book_wortschatz._accepted_forms(w)}
                gap_words = {m.casefold() for sentence, _ in data["gaps"] for m in book_wortschatz.BRACE.findall(sentence)}
                gap_words |= {w["german_word"].casefold() for w in data["words"]}
                for q in built["zuordnung"]:
                    self.assertTrue({i["text"] for i in q["config"]["items"]} <= labels, (level, number))
                for q in built.get("schreiben", []):
                    self.assertTrue(set(q["config"]["accepted"]) <= forms, (level, number))
                for q in built["lueckentext"]:
                    for gap in q["config"]["gaps"].values():
                        self.assertTrue({o.casefold() for o in gap["options"]} <= gap_words, (level, number, gap))


class TestA1AddedQuestions(unittest.TestCase):
    def test_sections_without_a_book_task_are_graded_now(self):
        for number, sections in ADDED.items():
            data, keys = b1_book.layout(number, "A1"), b1_book.keys(number, "A1")
            self.assertNotIn('"accept"', json.dumps(data, ensure_ascii=False))
            for section in sections:
                blocks = data["sections"][section][-1]["blocks"]
                self.assertEqual([b["type"] for b in blocks], ["quiz", "submit"], (number, section))
                self.assertTrue(book_answers.is_closed(data, section), (number, section))
                ids = [i["id"] for i in blocks[0]["items"]]
                self.assertEqual(set(ids), set(book_answers.graded_ids(data, section)), (number, section))
                right = {i: keys["answers"][i]["accept"][0] for i in ids}
                graded = book_answers.grade(number, data, section, right)
                self.assertEqual((graded["correct"], graded["total"], graded["confirmed"]), (len(ids), len(ids), True), (number, section))
                self.assertEqual(book_answers.grade(number, data, section, {})["correct"], 0)

    def test_other_lessons_keep_their_book_layout(self):
        data = b1_book.layout(2, "A1")
        self.assertNotIn('"quiz"', json.dumps(data["sections"]))


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestWortschatzSetsInTheDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.api.dependencies.progress import require_lesson_access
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
        cls.student = User(email=f"wt-{tag}@test.local", username=f"wt_{tag}", password_hash="x", is_active=True, is_verified=True,
                           is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz", first_name="w", last_name="Tester")
        s.add(cls.student)
        lang = Language(code=f"t{tag}", locale=f"t-{tag}", name=f"Wtest {tag}")
        s.add(lang)
        s.flush()
        course = Course(language_id=lang.id, level="A1", title=f"A1 wtest {tag}", order_index=1, is_active=True)
        s.add(course)
        s.flush()
        module = Module(course_id=course.id, number=1, title="Modul 1", order_index=1, is_active=True)
        s.add(module)
        s.flush()
        cls.lesson = Lesson(module_id=module.id, number=1, title="L1", duration=10, is_published=True)
        s.add(cls.lesson)
        s.commit()
        cls.app.dependency_overrides[require_lesson_access] = lambda: cls.student
        cls.plan_ids = []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.api.dependencies.progress import require_lesson_access
        from app.models.audit_log import AuditLog
        from app.models.language import Language
        from app.models.user import User

        cls.app.dependency_overrides.pop(require_lesson_access, None)
        s = cls.sess
        s.rollback()
        for plan_id in cls.plan_ids:
            s.execute(delete(AuditLog).where(AuditLog.details.contains(plan_id)))
        s.execute(delete(Language).where(Language.code == f"t{cls.tag}"))  # cascades course / lesson / sets / attempts
        s.execute(delete(User).where(User.id == cls.student.id))
        s.commit()
        s.close()
        cls.engine.dispose()

    def weg_words(self):
        r = self.client.get(f"/api/v1/lms/lessons/{self.lesson.id}/weg/result")
        self.assertEqual(r.status_code, 200, r.text)
        return next(x for x in r.json()["sections"] if x["key"] == "wortschatz")

    def test_plan_apply_take_and_points(self):
        from sqlalchemy import select

        from app.models.lesson_skill import SkillExerciseQuestion
        from app.scripts import book_wortschatz_tests as script

        with mock.patch.object(script, "_lessons", lambda db, level: {1: self.lesson}):
            plan = script.build_plan(self.sess, ("A1",), [1])
            self.plan_ids.append(plan["id"])
            expected = [s["key"] for s in book_wortschatz.build("A1", 1)]
            self.assertEqual([t["content_id"] for t in plan["todo"]], [f"a1wt-L01-{k}" for k in expected])
            script.apply(self.sess, plan)
            self.assertEqual(script.build_plan(self.sess, ("A1",), [1])["todo"], [])  # a second run creates nothing

        base = f"/api/v1/lesson-skills/{self.lesson.id}/exercises/wortschatz"
        r = self.client.get(base)
        self.assertEqual(r.status_code, 200, r.text)
        sets = r.json()["exercises"]
        self.assertEqual(len(sets), len(expected))
        for secret in ('"accepted"', '"pairs"', '"is_correct"'):
            self.assertNotIn(secret, r.text)
        self.assertEqual(self.weg_words()["points"], 0)

        for done, item in enumerate(sets, start=1):
            rows = list(self.sess.scalars(select(SkillExerciseQuestion).where(SkillExerciseQuestion.exercise_id == uuid.UUID(item["id"]))))
            attempt = self.client.post(f"{base}/{item['id']}/start").json()
            answers = {str(q.id): right_answer(q) for q in rows}
            result = self.client.post(f"{base}/{item['id']}/submit", json={"attempt_id": attempt["id"], "answers": answers})
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()["score"], 100, item["title"])
            if done == 1:
                self.assertTrue(0 < self.weg_words()["points"] < 10)
        words = self.weg_words()
        self.assertEqual((words["status"], words["points"]), ("completed", 10))


if __name__ == "__main__":
    unittest.main()
