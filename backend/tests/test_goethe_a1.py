"""Goethe A1 Modelltests (owner 2026-11-30): the official Fit in Deutsch 1 scoring and the AI rules (pure), the ten data files, route auth, and
against PostgreSQL (VIZU_WB_TEST_DB_URL) the full flow: import (plan → apply, empty content reused, re-run changes nothing), keys + audio before
publishing, exam mode on the shared engine, AI grading (mocked), override, pass / fail, certificate, access. The AI is never called."""

import io
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import goethe_a1_import as importer
from app.services.mock_exam import multilevel_ai as ai

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestScoring(unittest.TestCase):
    def test_points_and_total(self):
        self.assertEqual((goethe.TOTAL_MAX, goethe.POINTS_MAX), (100, {"LESEN": 25, "HOEREN": 25, "SCHREIBEN": 25, "SPRECHEN": 25}))
        full = {t: 12 for t in goethe.FACTORS}
        self.assertEqual(goethe.total(full), 100)
        self.assertEqual(goethe.total({t: 0 for t in full}), 0)
        self.assertEqual(goethe.total({"HOEREN": 7, "LESEN": 9, "SCHREIBEN": 8, "SPRECHEN": 8}), 67)  # 14.6 + 18.8 + 16.7 + 16.7 = 66.8 → 67
        self.assertEqual(goethe.points("HOEREN", 8), 16.7)

    def test_a_part_is_passed_from_15_of_25_points(self):
        self.assertEqual([goethe.section_passed("LESEN", r) for r in (None, 0, 6, 7, 8, 12)], [False, False, False, False, True, True])  # raw 7 = 14.6, raw 8 = 16.7

    def test_grades(self):
        for points, name in ((100, "SEHR_GUT"), (84, "SEHR_GUT"), (83, "GUT"), (67, "GUT"), (66, "BEFRIEDIGEND"), (60, "BEFRIEDIGEND")):
            self.assertEqual(goethe.grade(points), name, points)
        self.assertEqual(goethe.grade(90, all_passed=False), "NICHT_BESTANDEN")  # one part below 15 of 25: the exam is not passed

    def test_schreiben_rules(self):
        long = "Hallo Anna, " + "ich spiele gern Fußball mit meinen Freunden. " * 5
        self.assertEqual(goethe.validate_schreiben({"inhalt": 3, "form": 2}, long)["raw"], 10)
        medium = " ".join(["Wort"] * 25)
        self.assertEqual(goethe.validate_schreiben({"inhalt": 3, "form": 3}, medium)["raw"], 10)  # 20–29 words: Inhalt at most 2
        self.assertEqual(goethe.validate_schreiben({"inhalt": 3, "form": 3}, "Ich bin Ali")["raw"], 8)  # under 20 words: at most 1
        self.assertEqual(goethe.validate_schreiben({"inhalt": 0, "form": 3}, long)["raw"], 0)
        self.assertEqual(goethe.validate_schreiben({"inhalt": 3, "form": 0}, long)["raw"], 0)
        self.assertEqual(goethe.validate_schreiben(None, "  ")["raw"], 0)
        for bad in ({"inhalt": 4, "form": 1}, {"inhalt": 1}, "x"):
            with self.assertRaises(ai.InvalidAIResult):
                goethe.validate_schreiben(bad, long)

    def test_sprechen_rules(self):
        heard = {"pronunciation": "gut", "intelligibility": "gut", "fluency": "gut"}
        parts = [{"key": k, "title": t, "submission": object(), "transcript": "Ich heiße Ali.", "observations": heard}
                 for k, t, _ in goethe.SPRECHEN_TASKS]
        answer = {"tasks": [{"task": "1", "score": 2}, {"task": "2", "score": 3}, {"task": "3", "score": 4}], "aussprache": 2}
        result = goethe.validate_sprechen(answer, parts)
        self.assertEqual((result["raw"], result["raw_max"], result["needs_admin"]), (11, 12, False))
        parts[2] |= {"transcript": "", "submission": None}  # not recorded: 0 without the AI
        self.assertEqual(goethe.validate_sprechen(answer, parts)["raw"], 7)
        parts[0] |= {"observations": None}  # nobody heard it: pronunciation not judged, the Super Admin decides
        result = goethe.validate_sprechen(answer, parts)
        self.assertEqual((result["raw"], result["needs_admin"]), (5, True))
        with self.assertRaises(ai.InvalidAIResult):
            goethe.validate_sprechen({"tasks": [{"task": "1", "score": 3}]}, parts)


class TestData(unittest.TestCase):
    def test_ten_complete_modelltests(self):
        docs = importer.load_docs()
        self.assertEqual([d["number"] for d in docs], list(range(1, 11)))
        for doc in docs:
            built = importer.build(doc)
            self.assertEqual({t: len(k["teile"]) for t, k in built.items()}, importer.TEIL_COUNTS)
            lesen = [q for t in built["LESEN"]["teile"] for q in t["questions"]]
            self.assertEqual([q["no"] for q in lesen], [str(i) for i in range(1, 13)])
            self.assertTrue(all(sum(o["correct"] for o in q["options"]) == 1 for q in lesen), doc["number"])
            hoeren = [q for t in built["HOEREN"]["teile"] for q in t["questions"]]
            self.assertEqual(len(hoeren), 12)
            self.assertFalse(any(o["correct"] for q in hoeren for o in q["options"]))  # the owner adds them
            for part in ("h1", "s3"):
                picture = importer.DATA_DIR / "images" / f"ga{doc['number']:02d}-{part}.jpg"
                self.assertEqual(picture.read_bytes()[:2], b"\xff\xd8", picture.name)


    def test_answer_key_of_the_book(self):
        from app.scripts import goethe_a1_keys

        keys = goethe_a1_keys.load_keys()
        for doc in importer.load_docs():
            lesen = [q[4] for q in doc["l1"]] + [s[1] for s in doc["l2"]]
            self.assertEqual(keys[doc["number"]]["LESEN"], lesen, doc["number"])


class TestRoutesAuth(unittest.TestCase):
    def test_401_403(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from types import SimpleNamespace

        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        urls = ["/api/v1/goethe-a1/exams", "/api/v1/goethe-a1/history", "/api/v1/admin/goethe-a1/tests", "/api/v1/admin/goethe-a1/attempts",
                "/api/v1/admin/multilevel-audio?exam=goethe-a1"]
        for url in urls:
            self.assertEqual(client.get(url).status_code, 401, url)
        for role, forbidden in (("STUDENT", urls[2:]), ("TEACHER", urls[3:4]), ("SUPPORT", urls[3:4])):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role)
            try:
                for url in forbidden:
                    self.assertEqual(client.get(url).status_code, 403, (role, url))
            finally:
                app.dependency_overrides.pop(get_current_user, None)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestGoetheFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, func, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.storage.local import LocalStorage
        from app.models.certification_provider import CertificationProvider
        from app.models.kompetenz import Kompetenz
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.teil import Teil
        from app.models.user import User
        from app.services.mock_exam import multilevel_exam_service as exam

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        provider = db.scalar(select(CertificationProvider).where(CertificationProvider.code == "GOETHE"))
        cls.created_provider = provider is None
        if provider is None:
            provider = CertificationProvider(name="Goethe", code="GOETHE", is_active=True)
            db.add(provider)
            db.flush()
        level = db.scalar(select(MockExamLevel).where(MockExamLevel.provider_id == provider.id, MockExamLevel.level == "A1"))
        if level is not None and db.scalar(select(func.count()).select_from(ModelTest).where(ModelTest.level_id == level.id)):
            db.close()
            raise unittest.SkipTest("the test database already holds Goethe A1 Modelltests")
        cls.created_level = level is None
        if level is None:
            level = MockExamLevel(provider_id=provider.id, level="A1", is_active=True, sort_order=1)
            db.add(level)
            db.flush()
        tests = [ModelTest(level_id=level.id, title=f"Modelltest {n}", status="DRAFT", sort_order=n) for n in range(1, 11)]
        db.add_all(tests)
        db.flush()
        # what production has: Modelltest 1 already holds an empty Lesen Kompetenz with one empty Teil
        empty = Kompetenz(model_test_id=tests[0].id, type="LESEN", title="Lesen", total_points=25, duration_minutes=60, sort_order=1)
        db.add(empty)
        db.flush()
        teil = Teil(kompetenz_id=empty.id, title="Teil 1", points=0, sort_order=1)
        db.add(teil)
        tag = uuid.uuid4().hex[:6]
        users = []
        for name, role in (("a", "STUDENT"), ("b", "STUDENT"), ("s", "SUPER_ADMIN")):
            u = User(email=f"ga1-{name}-{tag}@test.local", username=f"ga1_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                     is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz", premium_until=None,
                     first_name="Test", last_name=name.upper())
            db.add(u)
            users.append(u)
        db.commit()
        cls.provider_id, cls.level_id = provider.id, level.id
        cls.test_ids = [t.id for t in tests]
        cls.empty_ids = (empty.id, teil.id)
        cls.user_ids = [u.id for u in users]
        db.close()
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.patches = [patch.object(LocalStorage, "ROOT", root / "uploads"),
                       patch.object(exam.speaking_storage, "_inside_root", lambda name: root / "speaking" / name)]
        for p in cls.patches:
            p.start()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(ModelTest).where(ModelTest.id.in_(cls.test_ids)))
            if cls.created_level:
                db.execute(delete(MockExamLevel).where(MockExamLevel.id == cls.level_id))
            if cls.created_provider:
                db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(cls.user_ids)))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_(cls.user_ids)))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.commit()
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    # ---------------- helpers ----------------

    def _users(self, db):
        from app.models.user import User

        return [db.get(User, i) for i in self.user_ids]

    def _run_section(self, db, student, attempt_id, section, correct: int = 0, text: str = "", record: bool = False):
        import asyncio

        from starlette.datastructures import Headers, UploadFile

        from app.models.mock_question import MockQuestion
        from app.services.mock_exam import multilevel_exam_service as exam

        exam.start_section(db, student, attempt_id, section)
        paper = exam.section_paper(db, student, attempt_id, section)
        self.assertNotIn("is_correct", repr(paper))
        questions = [q for t in paper["teile"] for q in t["questions"]]
        for i, q in enumerate(questions):
            options = db.get(MockQuestion, q["id"]).options
            right = next(o for o in options if o.is_correct)
            wrong = next(o for o in options if not o.is_correct)
            exam.save_answer(db, student, attempt_id, section, q["id"], [(right if i < correct else wrong).id])
        for t in paper["teile"]:
            if t["writing_task"] and text:
                exam.save_writing(db, student, attempt_id, t["writing_task"]["id"], text)
            if t["speaking_task"] and record:
                upload = UploadFile(io.BytesIO(b"\x1aE\xdf\xa3" + b"0" * 4000), filename="a.webm", headers=Headers({"content-type": "audio/webm"}))
                asyncio.run(exam.upload_recording(db, student, attempt_id, t["speaking_task"]["id"], upload))
        exam.submit_section(db, student, attempt_id, section)
        return paper

    def _grade_open_parts(self, db, attempt_id):
        from sqlalchemy import select

        from app.models.mock_attempt_section import MockAttemptSection

        def call(prompt):
            if "Sprechen" in prompt:
                return {"tasks": [{"task": "1", "score": 2}, {"task": "2", "score": 3}, {"task": "3", "score": 3}], "aussprache": 2}, "mock"
            return {"inhalt": 3, "form": 2}, "mock"

        def transcribe(parts):
            for p in parts:
                p["transcript"] = "Ich heiße Ali und komme aus Taschkent." if p["submission"] else ""
                p["observations"] = {"pronunciation": "klar", "intelligibility": "gut", "fluency": "gut"} if p["submission"] else None

        ids = list(db.scalars(select(MockAttemptSection.id).where(MockAttemptSection.attempt_id == attempt_id,
                                                                  MockAttemptSection.ai_status == "PENDING")))
        with patch.object(ai, "_call", call), patch.object(ai, "_transcribe", transcribe):
            for section_id in ids:
                self.assertEqual(ai.claim(db, section_id), section_id)
                self.assertEqual(ai.run_claimed(db, section_id), "DONE")
        return len(ids)

    # ---------------- the flow ----------------

    def test_flow(self):
        from sqlalchemy import select

        from app.models.kompetenz import Kompetenz
        from app.models.listening_content import ListeningContent
        from app.models.model_test import ModelTest
        from app.models.notification import Notification
        from app.models.teil import Teil
        from app.models.mock_test_attempt import MockTestAttempt
        from app.services.certificate import pdf_access, registry
        from app.services.mock_exam import goethe_a1_certificate as goethe_certificates
        from app.services.mock_exam import multilevel_audio, multilevel_keys, multilevel_service
        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            student, other, admin = self._users(db)
            first = self.test_ids[0]

            plan = importer.plan(db)
            self.assertEqual([i["action"] for i in plan["items"]], ["fill"] * 10)
            with self.assertRaises(RuntimeError):
                importer.apply(db, "wrong")
            self.assertEqual(importer.apply(db, plan["plan_id"])["filled"], list(range(1, 11)))
            self.assertEqual([i["action"] for i in importer.plan(db)["items"]], ["skip"] * 10)
            lesen = db.scalar(select(Kompetenz).where(Kompetenz.model_test_id == first, Kompetenz.type == "LESEN"))
            self.assertEqual((lesen.id, lesen.duration_minutes, lesen.total_points), (self.empty_ids[0], 20, 25))
            self.assertIn(self.empty_ids[1], [t.id for t in db.scalars(select(Teil).where(Teil.kompetenz_id == lesen.id))])

            ready = multilevel_service.readiness(db, first)
            self.assertEqual((ready["questions"], ready["keys_set"], len(ready["missing_audio"]), ready["publishable"], ready["missing_sections"]),
                             (24, 12, 2, False, []))
            with self.assertRaises(HTTPException):
                multilevel_service.assert_publishable(db, first)
            with self.assertRaises(HTTPException):  # a DRAFT test cannot be started
                exam.start_attempt(db, student, first)
            cards = exam.list_exams(db, student, goethe.level_ids(db))
            self.assertEqual((len(cards), cards[0]["state"], cards[0]["total_minutes"]), (10, "PREPARING", 75))
            self.assertNotIn(first, [c["model_test_id"] for c in exam.list_exams(db, student)])  # not in the Multilevel list

            from app.scripts import goethe_a1_keys

            key_plan = goethe_a1_keys.plan(db)
            self.assertEqual(sum(len(i["new"]) for i in key_plan["items"]), 120)  # the Hören keys; Lesen came with the import
            self.assertEqual([i["corrected"] for i in key_plan["items"] if i["corrected"]], [])
            with self.assertRaises(RuntimeError):
                goethe_a1_keys.apply(db, "wrong")
            self.assertEqual(goethe_a1_keys.apply(db, key_plan["plan_id"])["sections_saved"], 10)
            self.assertEqual([i for i in goethe_a1_keys.plan(db)["items"] if i["new"] or i["corrected"]], [])
            self.assertEqual(multilevel_service.readiness(db, first)["keys_set"], 24)
            table = multilevel_keys.apply_keys(db, admin, first, "HOEREN", {n: ("a" if n <= 6 else "r") for n in range(1, 13)},
                                               require_complete=True)
            self.assertTrue(table["complete"])
            overview = multilevel_audio.overview(db, "goethe-a1")
            self.assertEqual((len(overview["tests"]), overview["total"], overview["tests"][0]["shared"]), (10, 20, None))
            multilevel_audio._refuse_shared(db, db.get(ModelTest, first))  # Modelltest 1 has one audio per Teil here
            for lc in db.scalars(select(ListeningContent).join(Teil, ListeningContent.teil_id == Teil.id)
                                 .join(Kompetenz, Teil.kompetenz_id == Kompetenz.id).where(Kompetenz.model_test_id.in_(self.test_ids[:2]))):
                lc.audio_url = "/uploads/audio/test.mp3"
            multilevel_keys.apply_keys(db, admin, self.test_ids[1], "HOEREN", {n: ("a" if n <= 6 else "r") for n in range(1, 13)})
            for test_id in self.test_ids[:2]:
                multilevel_service.assert_publishable(db, test_id)
                db.get(ModelTest, test_id).status = "PUBLISHED"
            db.commit()

            cards = exam.list_exams(db, student, goethe.level_ids(db))
            self.assertEqual([c["is_locked"] for c in cards[:2]], [False, True]) # Modelltest 1: only the first attempt; the rest require the A1 course
            with self.assertRaises(HTTPException) as locked:
                exam.start_attempt(db, student, self.test_ids[1])
            self.assertEqual(locked.exception.status_code, 403)

            attempt = exam.start_attempt(db, student, first)
            self.assertEqual(attempt.max_score, 100)
            paper = self._run_section(db, student, attempt.id, "HOEREN", correct=8)
            self.assertTrue(paper["teile"][0]["image_url"].endswith("ga01-h1.jpg"))
            self._run_section(db, student, attempt.id, "LESEN", correct=12)
            self._run_section(db, student, attempt.id, "SCHREIBEN", text="Hallo Hanna, " + "ich gehe gern in die Schule. " * 6)
            paper = self._run_section(db, student, attempt.id, "SPRECHEN", record=True)
            self.assertTrue(paper["teile"][2]["speaking_task"]["image_url"].endswith("ga01-s3.jpg"))
            pending = exam.results(db, student, attempt.id)
            self.assertEqual((pending["status"], pending["total_score"], pending["certificate"]["available"]), ("SUBMITTED", None, False))
            self.assertEqual(self._grade_open_parts(db, attempt.id), 2)

            result = exam.results(db, student, attempt.id)
            # raw Hören 8, Lesen 12, Schreiben (3 + 2) × 2 = 10, Sprechen 2 + 3 + 3 + 2 = 10 → 16.7 + 25 + 20.8 + 20.8 = 83.3 → 83, all four parts passed
            self.assertEqual((result["status"], result["total_score"], result["result_level"], result["passed"]), ("GRADED", 83, "GUT", True))
            with self.assertRaises(HTTPException) as second_free:
                exam.start_attempt(db, student, first)
            self.assertEqual((second_free.exception.status_code, second_free.exception.detail), (403, "PREMIUM_REQUIRED"))
            self.assertEqual({s["type"]: (s["score"], s["max"], s["points"], s["level"]) for s in result["sections"]},
                             {"LESEN": (12, 12, 25, None), "HOEREN": (8, 12, 16.7, None), "SCHREIBEN": (10, 12, 20.8, None), "SPRECHEN": (10, 12, 20.8, None)})
            self.assertEqual([s["passed"] for s in result["sections"]], [True, True, True, True])
            self.assertEqual(result["sections"][2]["evaluation"]["max_converted_score"], 12)
            note = db.scalar(select(Notification).where(Notification.user_id == student.id).order_by(Notification.created_at.desc()))
            self.assertEqual(note.link_path, f"/vorbereitung/goethe-a1/ergebnis/{attempt.id}")
            self.assertIn("83 / 100", note.message)
            self.assertEqual([h["attempt_id"] for h in exam.history(db, student, goethe.level_ids(db))], [attempt.id])
            self.assertEqual(exam.history(db, student), [])
            with self.assertRaises(HTTPException) as foreign:
                exam.results(db, other, attempt.id)
            self.assertEqual(foreign.exception.status_code, 404)

            item = result["certificate"]["item_id"]
            self.assertTrue(result["certificate"]["number"].startswith("VIZU-GA1-"))
            mine = registry.for_student(db, student)["items"]
            self.assertEqual([(i["id"], i["score"], i["score_max"], i["type_label"]) for i in mine],
                             [(item, 83, 100, "VIZU-Academy Vorbereitung zum Goethe")])
            self.assertTrue(pdf_access.certificate_pdf(db, item, student).body.startswith(b"%PDF"))
            with self.assertRaises(HTTPException):
                pdf_access.certificate_pdf(db, item, other)

            with self.assertRaises(HTTPException) as too_high:
                exam.override_section(db, admin, attempt.id, "HOEREN", 13, "Test")
            self.assertEqual(too_high.exception.status_code, 422)
            detail = exam.override_section(db, admin, attempt.id, "HOEREN", 0, "Test override")
            # Hören 0: the exam is no longer passed (a part below 15), but three parts are, so the certificate stays and lists those three
            self.assertEqual((detail["total_score"], detail["result_level"], detail["passed"], detail["certificate"]["available"]), (67, "NICHT_BESTANDEN", False, True))
            self.assertEqual(len(goethe_certificates.build(db, db.get(MockTestAttempt, attempt.id)).parts), 3)
            exam.override_section(db, admin, attempt.id, "SPRECHEN", 0, "Test override")
            detail = exam.override_section(db, admin, attempt.id, "SCHREIBEN", 0, "Test override")
            self.assertEqual((detail["total_score"], detail["certificate"]["available"]), (25, True))  # only Lesen is left
            self.assertEqual([p[0] for p in goethe_certificates.build(db, db.get(MockTestAttempt, attempt.id)).parts], ["Lesen"])
            detail = exam.override_section(db, admin, attempt.id, "LESEN", 0, "Test override")
            self.assertEqual((detail["total_score"], detail["result_level"], detail["certificate"]["reason"]), (0, "NICHT_BESTANDEN", "NOT_PASSED"))
            with self.assertRaises(HTTPException):
                pdf_access.certificate_pdf(db, item, student)
            self.assertEqual(registry.for_student(db, student)["items"], [])
            self.assertEqual(len(exam.admin_attempts(db, level_ids=goethe.level_ids(db))), 1)
            self.assertEqual(exam.admin_tests(db, goethe.level_ids(db))[0]["attempts"], 1)

            # Modelltest 1 is free once: a second start of the same student is paid (A1 course / Premium)
            with self.assertRaises(HTTPException) as again:
                exam.start_attempt(db, student, first)
            self.assertEqual((again.exception.status_code, again.exception.detail), (403, "PREMIUM_REQUIRED"))
            self.assertTrue(exam.list_exams(db, student, goethe.level_ids(db))[0]["is_locked"])

            # two parts passed, two never taken: the exam is not passed, but the certificate lists the two passed parts (the other student's free first attempt)
            second = exam.start_attempt(db, other, first)
            self._run_section(db, other, second.id, "HOEREN", correct=12)
            self._run_section(db, other, second.id, "LESEN", correct=12)
            exam.finish_attempt(db, other, second.id)
            result = exam.results(db, other, second.id)
            self.assertEqual((result["total_score"], result["result_level"], result["passed"], result["certificate"]["available"]),
                             (50, "NICHT_BESTANDEN", False, True))

            # the untimed generic endpoints are closed for these tests too
            from app.api.mock_exam.attempt_router import _ensure_not_multilevel

            with self.assertRaises(HTTPException):
                _ensure_not_multilevel(db, first)

            self._upload_folder(db)

    def _upload_folder(self, db):
        """The script for the book's audio folder: 20 files by name, empty Teile only, publish through the normal rule."""
        import asyncio

        from app.models.audio_file import AudioFile
        from app.models.model_test import ModelTest
        from app.scripts import goethe_a1_audio
        from app.services.audio_files import service as audio_service

        folder = Path(self.tmp.name) / "book-audio"
        folder.mkdir()
        for n in range(1, 11):
            for part in (1, 2):
                (folder / f"Arena A1 - {n:02d} - Test{n}, Teil{part}.mp3").write_bytes(b"ID3" + f"{n}-{part}".encode() + b"0" * 4000)
        (folder / "00 - Intro.mp3").write_bytes(b"ID3intro")
        with patch.object(audio_service.skill_admin.listening_storage, "ROOT", Path(self.tmp.name) / "audio"), \
                patch.object(audio_service.skill_admin, "_store_audio") as store, \
                patch.object(audio_service, "probe_duration_ms", return_value=1000):
            async def fake_store(upload):
                name = f"{uuid.uuid4().hex}.mp3"
                (Path(self.tmp.name) / "audio").mkdir(exist_ok=True)
                (Path(self.tmp.name) / "audio" / name).write_bytes(await upload.read())
                return name, "mp3"

            store.side_effect = fake_store
            plan = goethe_a1_audio.plan(db, folder)
            actions = [i["action"] for i in plan["items"]]
            self.assertEqual((actions.count("keep"), actions.count("upload")), (4, 16))  # Modelltest 1 and 2 already have audio
            for n in range(3, 11):  # Hören keys are all in (goethe_a1_keys above), so audio completes every test
                self.assertEqual(db.get(ModelTest, self.test_ids[n - 1]).status, "DRAFT")
            result = asyncio.run(goethe_a1_audio.apply(db, folder, plan["plan_id"], publish=True))
            self.assertEqual((result["uploaded"], result["published"]), (16, list(range(3, 11))))
            self.assertEqual({db.get(ModelTest, i).status for i in self.test_ids}, {"PUBLISHED"})
            self.assertEqual({i["action"] for i in goethe_a1_audio.plan(db, folder)["items"]}, {"keep"})
            self._plays_in_the_exam(db, self.test_ids[2])
            (folder / "Arena A1 - 05 - Test5, Teil1.mp3").unlink()
            with self.assertRaises(RuntimeError):
                goethe_a1_audio.plan(db, folder)
        from sqlalchemy import delete, select

        ids = [i for i in db.scalars(select(AudioFile.id).where(AudioFile.original_name.like("GoetheA1_%")))]
        self.addCleanup(self._drop_audio, ids)

    def _plays_in_the_exam(self, db, test_id):
        """A student's Hören paper carries a signed link per Teil, and that link opens the file (not as a shared Multilevel audio)."""
        from urllib.parse import parse_qs, urlparse

        from app.services.mock_exam import multilevel_audio
        from app.services.mock_exam import multilevel_exam_service as exam

        student = self._users(db)[0]
        section = next(s for s in exam.admin_preview(db, test_id, student.id)["sections"] if s["type"] == "HOEREN")
        self.assertIsNone(section["shared_audio"])
        self.assertEqual(len(section["teile"]), 2)
        for teil in section["teile"]:
            url = urlparse(teil["audio_url"])
            content_id = uuid.UUID(url.path.rsplit("/", 1)[-1])
            token = parse_qs(url.query)["token"][0]
            with self.assertRaises(HTTPException):  # a draft would be refused; this one is published, a wrong slot never is
                multilevel_audio.stream_target(db, uuid.uuid4(), token)
            path, content_type = multilevel_audio.stream_target(db, content_id, token)
            self.assertTrue(path.is_file())
            self.assertEqual(content_type, "audio/mpeg")

    def _drop_audio(self, ids):
        from sqlalchemy import delete

        from app.models.audio_file import AudioFile

        with self.Session() as db:
            db.execute(delete(AudioFile).where(AudioFile.id.in_(ids)))
            db.commit()


if __name__ == "__main__":
    unittest.main()
