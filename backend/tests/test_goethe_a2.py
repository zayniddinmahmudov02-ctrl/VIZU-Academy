"""Goethe A2 Modelltests (owner 2026-12-11): the scoring (25 per part, 1.25 per right answer, pass 60 / written 45 / spoken 15) and the AI rules (pure), the ten
Modelltests of the JSON (400 automatic tasks, private data files), route auth, and against PostgreSQL (VIZU_WB_TEST_DB_URL) the full flow: import (plan → apply,
re-run changes nothing), the paper never shows keys or transcripts, the audio token is bound to the student's own open Hören section, access (Modelltest 1 one free
attempt, 2–10 paid), an all-correct and an all-wrong exam, the three pass conditions, results (transcripts only after the exam). The AI is never called."""

import asyncio
import io
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from app.services.mock_exam import goethe_a2 as goethe
from app.services.mock_exam import goethe_a2_import as importer
from app.services.mock_exam import multilevel_ai as ai

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
LONG = "Hallo Anna, " + "ich spiele gern Fußball mit meinen Freunden und wir treffen uns jede Woche im Park. " * 4


class TestScoring(unittest.TestCase):
    def test_points_and_total(self):
        self.assertEqual((goethe.TOTAL_MAX, goethe.POINTS_MAX), (100, {"LESEN": 25, "HOEREN": 25, "SCHREIBEN": 25, "SPRECHEN": 25}))
        self.assertEqual((goethe.points("LESEN", 20), goethe.points("LESEN", 1), goethe.points("HOEREN", 13), goethe.points("HOEREN", None)), (25.0, 1.25, 16.25, None))
        self.assertEqual(goethe.total({t: 20 for t in goethe.FACTORS}), 100)
        self.assertEqual(goethe.total({t: 0 for t in goethe.FACTORS}), 0)
        self.assertEqual(goethe.total({"LESEN": 12, "HOEREN": 12, "SCHREIBEN": 11, "SPRECHEN": 12}), 58)  # 47 × 1.25 = 58.75: rounded DOWN, never up to 59
        self.assertEqual(goethe.total_exact({"LESEN": 12, "HOEREN": 12, "SCHREIBEN": 11, "SPRECHEN": 12}), 58.75)

    def test_pass_needs_all_three_conditions(self):
        def ok(l, h, s, sp):
            return goethe.exam_ok({"LESEN": l, "HOEREN": h, "SCHREIBEN": s, "SPRECHEN": sp})

        self.assertTrue(ok(12, 12, 12, 12))  # 60 / 45 / 15 exactly
        self.assertFalse(ok(12, 12, 11, 12))  # 58.75
        self.assertFalse(ok(10, 10, 15, 13))  # total 60 but written 43.75
        self.assertFalse(ok(15, 15, 10, 11))  # total 63.75, written 50, speaking 13.75
        self.assertTrue(ok(20, 20, 20, 12))
        self.assertFalse(ok(20, 20, 20, 0))
        self.assertTrue(ok(12, 12, 12, 12) and goethe.section_passed("LESEN", 20) is None)

    def test_grades(self):
        for points, name in ((100, "SEHR_GUT"), (90, "SEHR_GUT"), (89, "GUT"), (80, "GUT"), (79, "BEFRIEDIGEND"), (70, "BEFRIEDIGEND"), (69, "BESTANDEN"), (60, "BESTANDEN"),
                             (59, "NICHT_BESTANDEN")):
            self.assertEqual(goethe.grade(points), name, points)
        self.assertEqual(goethe.grade(95, all_passed=False), "NICHT_BESTANDEN")

    def _parts(self, sms: str = LONG, mail: str = LONG):
        return [{"key": "1", "title": "SMS", "task": "t1", "answer": sms}, {"key": "2", "title": "E-Mail", "task": "t2", "answer": mail}]

    def test_schreiben_rules(self):
        full = {"aufgabe": 4, "kohaerenz": 2, "wortschatz": 2, "strukturen": 2, "explanation": "ok"}
        raw = {"tasks": [{"task": "1"} | full, {"task": "2"} | full]}
        self.assertEqual(goethe.validate_schreiben(raw, self._parts())["raw"], 20)
        short = goethe.validate_schreiben(raw, self._parts(sms="Hallo Anna ich komme nicht heute"))  # 6 words of 20: Aufgabenerfüllung capped at 1
        self.assertEqual((short["raw"], short["teile"][0]["score"], short["teile"][1]["score"]), (17, 7, 10))
        medium = goethe.validate_schreiben(raw, self._parts(sms=" ".join(["Wort"] * 17)))  # 17 of 20 words (85 %) → at most 3
        self.assertEqual(medium["teile"][0]["score"], 9)
        empty = goethe.validate_schreiben(raw, self._parts(mail="  "))
        self.assertEqual((empty["raw"], empty["teile"][1]["answered"]), (10, False))
        self.assertEqual(goethe.validate_schreiben(None, self._parts(sms="", mail=""))["raw"], 0)
        off_topic = {"tasks": [{"task": "1"} | full | {"aufgabe": 0}, {"task": "2"} | full]}
        self.assertEqual(goethe.validate_schreiben(off_topic, self._parts())["teile"][0]["score"], 0)
        for bad in ({"tasks": [{"task": "1"} | full | {"aufgabe": 5}, {"task": "2"} | full]}, {"tasks": [{"task": "1"} | full]}, "x"):
            with self.assertRaises(ai.InvalidAIResult):
                goethe.validate_schreiben(bad, self._parts())

    def test_sprechen_rules(self):
        heard = {"pronunciation": "gut", "intelligibility": "gut", "fluency": "gut"}
        parts = [{"key": k, "title": t, "submission": object(), "transcript": "Ich heiße Ali.", "observations": heard} for k, t in goethe.SPRECHEN_TASKS]
        answer = {"aufgabe": 5, "wortschatz": 4, "strukturen": 3, "aussprache": 2, "tasks": []}
        result = goethe.validate_sprechen(answer, parts)
        self.assertEqual((result["raw"], result["raw_max"], result["needs_admin"]), (14, 20, False))
        parts[1] |= {"transcript": "", "submission": None}
        parts[2] |= {"transcript": "", "submission": None}  # only one Teil answered: Aufgabenbewältigung at most 2
        self.assertEqual(goethe.validate_sprechen(answer, parts)["raw"], 11)
        parts[0] |= {"observations": None}  # nobody heard it: Aussprache is not judged, the Super Admin decides
        result = goethe.validate_sprechen(answer, parts)
        self.assertEqual((result["raw"], result["needs_admin"]), (9, True))
        silent = [{"key": k, "title": t, "submission": None, "transcript": "", "observations": None} for k, t in goethe.SPRECHEN_TASKS]
        self.assertEqual(goethe.validate_sprechen(None, silent)["raw"], 0)
        with self.assertRaises(ai.InvalidAIResult):
            goethe.validate_sprechen({"aufgabe": 6, "wortschatz": 1, "strukturen": 1, "aussprache": 1}, [p | {"transcript": "x"} for p in silent])


class TestCertificate(unittest.TestCase):
    """The A2 certificate exists only for a passed exam (no pass mark per part) — pure rules + PDF, no database."""

    def _attempt(self, **kw):
        from datetime import datetime, timezone
        from types import SimpleNamespace

        base = {"id": uuid.uuid4(), "status": "GRADED", "result_rule": "GA2", "total_score": 80, "result_level": "GUT",
                "submitted_at": datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc), "started_at": datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc)}
        return SimpleNamespace(**(base | kw))

    def test_only_a_graded_passed_exam_has_one(self):
        from app.services.mock_exam import goethe_a2_certificate as cert

        for level in ("SEHR_GUT", "GUT", "BEFRIEDIGEND", "BESTANDEN"):
            self.assertIsNone(cert.unavailable_reason(self._attempt(result_level=level)), level)
        self.assertEqual(cert.unavailable_reason(self._attempt(result_level="NICHT_BESTANDEN", total_score=59)), "NOT_PASSED")
        for bad in ({"status": "SUBMITTED", "total_score": None, "result_level": "PENDING"}, {"result_rule": "GA1"}, {"result_rule": None}, {"total_score": None}):
            self.assertEqual(cert.unavailable_reason(self._attempt(**bad)), "NOT_GRADED", bad)
        a = self._attempt()
        self.assertEqual(cert.view(a), {"available": True, "reason": None, "level": "A2", "number": cert.certificate_number(a), "item_id": f"ga2:{a.id}"})
        self.assertEqual(cert.view(self._attempt(result_level="NICHT_BESTANDEN")), {"available": False, "reason": "NOT_PASSED", "level": None, "number": None, "item_id": None})
        self.assertRegex(cert.certificate_number(a), r"^VIZU-GA2-2026-[0-9A-F]{10}$")

    def test_the_pdf_is_rendered_from_the_four_parts(self):
        from app.services.mock_exam import goethe_a2_certificate as cert
        from app.services.mock_exam.goethe_a1_certificate import CertificateData

        a = self._attempt()
        data = CertificateData(student_name="Test Student", test_title="Modelltest 3", total=80, grade="gut",
                               parts=(("Hören", 20.0, 25), ("Lesen", 21.25, 25), ("Schreiben", 18.75, 25), ("Sprechen", 20.0, 25)),
                               exam_date=a.submitted_at, certificate_number=cert.certificate_number(a), level="A2", all_passed=True)
        response = cert.certificate_pdf_response(data)
        self.assertEqual((response.media_type, response.body[:4], response.headers["cache-control"]), ("application/pdf", b"%PDF", "private, no-store"))
        self.assertGreater(len(response.body), 3000)
        self.assertIn("Goethe-A2-VIZU-GA2-2026-", response.headers["content-disposition"])


class TestData(unittest.TestCase):
    def test_ten_complete_modelltests(self):
        doc = importer.load_doc()
        self.assertEqual((len(doc["tests"]), doc["disclaimer"], doc["credits"]), (10, goethe.DISCLAIMER, goethe.CREDITS))
        correct_total = 0
        for t in doc["tests"]:
            built = importer.build(t)
            self.assertEqual({k: len(v["teile"]) for k, v in built.items()}, importer.TEIL_COUNTS)
            for section in ("LESEN", "HOEREN"):
                questions = [q for teil in built[section]["teile"] for q in teil["questions"]]
                self.assertEqual([q["no"] for q in questions], list(range(1, 21)), (t["number"], section))
                self.assertTrue(all(sum(c for _, c in q["options"]) == 1 for q in questions), (t["number"], section))
                correct_total += len(questions)
            self.assertEqual([len(q["options"]) for q in built["LESEN"]["teile"][3]["questions"]], [7] * 5)  # a–f and X
            self.assertEqual([len(q["options"]) for q in built["HOEREN"]["teile"][1]["questions"]], [9] * 5)
            for q in built["HOEREN"]["teile"][2]["questions"]:
                self.assertTrue(all(text.startswith("img:") for text, _ in q["options"]))
            self.assertEqual(len(built["SCHREIBEN"]["teile"]), 2)
            self.assertEqual([x["words"] for x in built["SCHREIBEN"]["teile"]], [20, 30])
        self.assertEqual(correct_total, 400)

    def test_data_is_not_public_and_the_logo_is_not_used(self):
        self.assertNotIn("public", importer.DATA_DIR.parts)
        self.assertFalse((importer.DATA_DIR / "images" / "vizu_logo.png").exists())
        self.assertEqual(len(list((importer.DATA_DIR / "images").glob("*.png"))), 169)

    def test_a_broken_file_is_refused(self):
        doc = importer.load_doc()
        doc["tests"][0]["lesen"]["teil1"]["items"][0]["answer"] = "z"
        doc["tests"][1]["hoeren"]["teil2"]["items"][0]["answer"] = doc["tests"][1]["hoeren"]["teil2"]["example"]["answer"]  # a letter used twice
        doc["credits"] = "other"
        problems = importer.validate(doc)
        self.assertEqual(len(problems), 3, problems)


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
        urls = ["/api/v1/goethe-a2/exams", "/api/v1/goethe-a2/history", "/api/v1/goethe-a2/info", "/api/v1/admin/goethe-a2/tests", "/api/v1/admin/goethe-a2/attempts",
                "/api/v1/vizu-pay/goethe-a2", "/api/v1/vizu-pay/goethe-a2/quote"]
        for url in urls:
            self.assertEqual(client.get(url).status_code, 401, url)
        self.assertEqual(client.post("/api/v1/vizu-pay/goethe-a2/orders").status_code, 401)
        self.assertEqual(client.get(f"/api/v1/multilevel-exam/audio-shared/{uuid.uuid4()}?token=bad").status_code, 401)
        for role, forbidden in (("STUDENT", urls[3:5]), ("TEACHER", urls[4:5]), ("SUPPORT", urls[4:5])):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role)
            try:
                for url in forbidden:
                    self.assertEqual(client.get(url).status_code, 403, (role, url))
            finally:
                app.dependency_overrides.pop(get_current_user, None)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestGoetheA2Flow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, func, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.storage.local import LocalStorage
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.user import User
        from app.services.lesson_skills import admin as skill_admin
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
        level = db.scalar(select(MockExamLevel).where(MockExamLevel.provider_id == provider.id, MockExamLevel.level == "A2"))
        if level is not None and db.scalar(select(func.count()).select_from(ModelTest).where(ModelTest.level_id == level.id)):
            db.close()
            raise unittest.SkipTest("the test database already holds Goethe A2 Modelltests")
        cls.created_level = level is None
        tag = uuid.uuid4().hex[:6]
        users = []
        for name, role in (("a", "STUDENT"), ("b", "STUDENT"), ("s", "SUPER_ADMIN")):
            u = User(email=f"ga2-{name}-{tag}@test.local", username=f"ga2_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                     is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz", premium_until=None, first_name="Test", last_name=name.upper())
            db.add(u)
            users.append(u)
        db.commit()
        cls.provider_id = provider.id
        cls.user_ids = [u.id for u in users]
        db.close()
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.patches = [patch.object(LocalStorage, "ROOT", root / "uploads"),
                       patch.object(exam.speaking_storage, "_inside_root", lambda name: root / "speaking" / name),
                       patch.object(skill_admin.listening_storage, "ROOT", root / "listening")]
        for p in cls.patches:
            p.start()
        (root / "listening").mkdir(parents=True, exist_ok=True)
        cls.root = root

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete, select

        from app.models.audio_file import AudioFile
        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.user import User

        with cls.Session() as db:
            level_ids = goethe.level_ids(db)
            db.execute(delete(ModelTest).where(ModelTest.level_id.in_(level_ids)))
            if cls.created_level:
                db.execute(delete(MockExamLevel).where(MockExamLevel.id.in_(level_ids)))
            if cls.created_provider:
                db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.execute(delete(AudioFile).where(AudioFile.created_by_id.in_(cls.user_ids)))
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

    def _fake_audio(self, db, admin, name: str, minutes: float = 14.0):
        from app.models.audio_file import AudioFile

        path = self.root / "listening" / name
        path.write_bytes(b"ID3" + b"\x00" * 2000)
        audio = AudioFile(storage_path=name, kind="ORIGINAL", original_name=name, content_type="audio/mpeg", size_bytes=path.stat().st_size,
                          duration_ms=int(minutes * 60000), sha256=uuid.uuid4().hex + uuid.uuid4().hex, created_by_id=admin.id)
        db.add(audio)
        db.commit()
        return audio

    def _run_section(self, db, student, attempt_id, section, correct: int = 0, text: str = "", record: bool = False):
        from app.models.mock_question import MockQuestion
        from app.services.mock_exam import multilevel_exam_service as exam
        from starlette.datastructures import Headers, UploadFile

        exam.start_section(db, student, attempt_id, section)
        paper = exam.section_paper(db, student, attempt_id, section)
        text_of_paper = repr(paper)
        self.assertNotIn("is_correct", text_of_paper)
        self.assertNotIn("transcript", text_of_paper)
        self.assertNotIn("explanation", text_of_paper)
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

    def _grade_open_parts(self, db, attempt_id, schreiben: int = 10, sprechen: int = 5):
        from sqlalchemy import select

        from app.models.mock_attempt_section import MockAttemptSection

        def call(prompt):
            if "Sprechen qismi" in prompt:
                tasks = [{"task": str(i), "explanation": "ok"} for i in (1, 2, 3)]
                return {"aufgabe": sprechen, "wortschatz": sprechen, "strukturen": sprechen, "aussprache": sprechen, "tasks": tasks}, "mock"
            values = {"aufgabe": 4, "kohaerenz": 2, "wortschatz": 2, "strukturen": 2, "explanation": "ok"}
            return {"tasks": [{"task": "1"} | values, {"task": "2"} | values], "summary": "ok"}, "mock"

        def transcribe(parts):
            for p in parts:
                p["transcript"] = "Ich heiße Ali und komme aus Taschkent." if p["submission"] else ""
                p["observations"] = {"pronunciation": "klar", "intelligibility": "gut", "fluency": "gut"} if p["submission"] else None

        ids = list(db.scalars(select(MockAttemptSection.id).where(MockAttemptSection.attempt_id == attempt_id, MockAttemptSection.ai_status == "PENDING")))
        with patch.object(ai, "_call", call), patch.object(ai, "_transcribe", transcribe):
            for section_id in ids:
                self.assertEqual(ai.claim(db, section_id), section_id)
                self.assertEqual(ai.run_claimed(db, section_id), "DONE")
        return len(ids)

    # ---------------- the flow ----------------

    def test_flow(self):
        from sqlalchemy import select

        from app.models.kompetenz import Kompetenz
        from app.models.model_test import ModelTest
        from app.models.notification import Notification
        from app.models.user_entitlement import PRODUCT_GOETHE_A2, SOURCE_PAYMENT, UserEntitlement
        from app.services.mock_exam import multilevel_audio, multilevel_service
        from app.services.mock_exam import multilevel_exam_service as exam
        from app.services.vizu_pay import access, goethe_a2_product
        from datetime import datetime, timezone

        with self.Session() as db:
            student, other, admin = self._users(db)

            # ---- import: plan → apply, nothing changes on a second run
            plan = importer.plan(db)
            self.assertEqual([i["action"] for i in plan["items"]], ["create"] * 10)
            with self.assertRaises(RuntimeError):
                importer.apply(db, "wrong")
            self.assertEqual(importer.apply(db, plan["plan_id"])["filled"], list(range(1, 11)))
            self.assertEqual([i["action"] for i in importer.plan(db)["items"]], ["skip"] * 10)
            tests = {t.sort_order: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id.in_(goethe.level_ids(db))))}
            self.assertEqual(sorted(tests), list(range(1, 11)))
            first, second = tests[1], tests[2]
            self.assertTrue(all(t.status == "DRAFT" for t in tests.values()))
            komps = {k.type: k for k in db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == first.id))}
            self.assertEqual({k: (v.total_points, v.duration_minutes) for k, v in komps.items()},
                             {"LESEN": (25, 30), "HOEREN": (25, 25), "SCHREIBEN": (25, 30), "SPRECHEN": (25, 15)})

            # ---- readiness: all 40 keys set, the audio of the Hören section is the one missing thing
            ready = multilevel_service.readiness(db, first.id)
            self.assertEqual((ready["questions"], ready["keys_set"], ready["missing_audio"], ready["publishable"], ready["missing_sections"]),
                             (40, 40, [multilevel_service.SHARED_AUDIO_MISSING], False, []))
            with self.assertRaises(HTTPException):
                multilevel_service.assert_publishable(db, first.id)
            with self.assertRaises(HTTPException):  # a DRAFT test cannot be started
                exam.start_attempt(db, student, first.id)
            audio = self._fake_audio(db, admin, "a2-1.mp3", minutes=14.2)
            asyncio.run(multilevel_audio.attach_shared(db, first.id, audio.id, admin))
            asyncio.run(multilevel_audio.attach_shared(db, second.id, self._fake_audio(db, admin, "a2-2.mp3", minutes=15.0).id, admin))
            db.refresh(komps["HOEREN"])
            self.assertEqual(komps["HOEREN"].duration_minutes, 15 + 5)  # ceil(14.2) + 5
            for t in (first, second):
                multilevel_service.assert_publishable(db, t.id)
                db.get(ModelTest, t.id).status = "PUBLISHED"
            db.commit()

            # ---- lists: own level only, Modelltest 1 is free once, 2–10 are locked
            cards = exam.list_exams(db, student, goethe.level_ids(db))
            self.assertEqual((len(cards), cards[0]["total_minutes"], cards[0]["state"], cards[2]["state"]), (10, 30 + 20 + 30 + 15, "NEW", "PREPARING"))
            self.assertEqual([c["is_locked"] for c in cards[:2]], [False, True])
            self.assertEqual(exam.list_exams(db, student), [])  # not in the Multilevel list
            with self.assertRaises(HTTPException) as locked:
                exam.start_attempt(db, student, second.id)
            self.assertEqual(locked.exception.status_code, 403)
            status = goethe_a2_product.status(db, student)
            self.assertEqual((status["product"]["price"], status["has_access"], status["included_with_a2"], status["tests"]["free"]), (29000, False, False, 1))
            from app.services.coin import catalog  # the Coin Shop lists the product next to the A1 one (server price, own status)

            shop = next(i for i in catalog.catalog(db, student)["items"] if i["key"] == "product:goethe_a2")
            self.assertEqual((shop["category"], shop["level"], shop["price_uzs"], shop["status"], shop["name"]), ("GOETHE", "A2", 29000, "AVAILABLE", "Goethe A2 Modelltest"))
            self.assertNotIn("product:goethe_a2", [a["key"] for a in catalog.my_products(db, student)["active"]])

            # ---- an all-correct exam: 100 points, passed
            attempt = exam.start_attempt(db, student, first.id)
            self.assertEqual(attempt.max_score, 100)
            paper = self._run_section(db, student, attempt.id, "HOEREN", correct=20)
            self.assertIsNotNone(paper["shared_audio"])
            self._run_section(db, student, attempt.id, "LESEN", correct=20)
            self._run_section(db, student, attempt.id, "SCHREIBEN", text=LONG)
            self._run_section(db, student, attempt.id, "SPRECHEN", record=True)
            pending = exam.results(db, student, attempt.id)
            self.assertEqual((pending["status"], pending["total_score"]), ("SUBMITTED", None))
            self.assertEqual(self._grade_open_parts(db, attempt.id, sprechen=5), 2)
            result = exam.results(db, student, attempt.id)
            self.assertEqual((result["status"], result["total_score"], result["result_level"], result["passed"]), ("GRADED", 100, "SEHR_GUT", True))
            self.assertEqual({s["type"]: (s["score"], s["max"], s["points"]) for s in result["sections"]},
                             {"LESEN": (20, 20, 25.0), "HOEREN": (20, 20, 25.0), "SCHREIBEN": (20, 20, 25.0), "SPRECHEN": (20, 20, 25.0)})
            self.assertEqual({k: result["a2"][k] for k in ("total_points", "written_points", "speaking_points", "total_ok", "written_ok", "speaking_ok")}, {"total_points": 100.0, "written_points": 75.0, "speaking_points": 25.0, "total_ok": True, "written_ok": True, "speaking_ok": True})
            # the transcripts and the per-question texts come only with the finished exam
            hoeren = next(s for s in result["sections"] if s["type"] == "HOEREN")
            self.assertEqual(len(hoeren["transcripts"]), 2)
            self.assertTrue(all(q["explanation"] for q in hoeren["review"][:5]))
            note = db.scalar(select(Notification).where(Notification.user_id == student.id).order_by(Notification.created_at.desc()))
            self.assertEqual(note.link_path, f"/vorbereitung/goethe-a2/ergebnis/{attempt.id}")

            # ---- the certificate of the passed exam: derived from the attempt, only its owner (or staff) gets the PDF
            from app.services.certificate import pdf_access, registry

            cert = result["certificate"]
            self.assertEqual((cert["available"], cert["reason"], cert["level"], cert["item_id"]), (True, None, "A2", f"ga2:{attempt.id}"))
            self.assertRegex(cert["number"], r"^VIZU-GA2-\d{4}-[0-9A-F]{10}$")
            pdf = pdf_access.certificate_pdf(db, cert["item_id"], student)
            self.assertEqual((pdf.media_type, pdf.body[:4], pdf.headers["cache-control"]), ("application/pdf", b"%PDF", "private, no-store"))
            self.assertIn("Goethe-A2", pdf.headers["content-disposition"])
            with self.assertRaises(HTTPException) as nope:
                pdf_access.certificate_pdf(db, cert["item_id"], other)
            self.assertEqual(nope.exception.status_code, 404)
            self.assertEqual(pdf_access.certificate_pdf(db, cert["item_id"], None).status_code, 200)  # the admin path (no owner)
            mine = [i for i in registry.for_student(db, student)["items"] if i["id"].startswith("ga2:")]
            self.assertEqual([(i["id"], i["level"], i["score"], i["score_max"], i["certificate_number"]) for i in mine], [(cert["item_id"], "A2", 100, 100, cert["number"])])
            self.assertEqual([i for i in registry.for_student(db, other)["items"] if i["id"].startswith("ga2:")], [])
            with self.assertRaises(HTTPException) as again:  # Modelltest 1: only the first attempt is free
                exam.start_attempt(db, student, first.id)
            self.assertEqual((again.exception.status_code, again.exception.detail), (403, "PREMIUM_REQUIRED"))
            with self.assertRaises(HTTPException) as foreign:
                exam.results(db, other, attempt.id)
            self.assertEqual(foreign.exception.status_code, 404)
            self.assertEqual([h["attempt_id"] for h in exam.history(db, student, goethe.level_ids(db))], [attempt.id])
            self.assertEqual(exam.history(db, student), [])

            # ---- an all-wrong exam (student b, who bought the A2 Modelltests): 0 points, not passed
            db.add(UserEntitlement(user_id=other.id, product=PRODUCT_GOETHE_A2, source=SOURCE_PAYMENT, granted_at=datetime.now(timezone.utc)))
            db.commit()
            access._session_cache(other, "ga2_entitlement").clear()
            self.assertTrue(access.can_access_model_test(db.get(ModelTest, second.id), other))
            attempt2 = exam.start_attempt(db, other, second.id)
            self._run_section(db, other, attempt2.id, "LESEN", correct=0)
            self._run_section(db, other, attempt2.id, "HOEREN", correct=0)
            self._run_section(db, other, attempt2.id, "SCHREIBEN", text="")
            self._run_section(db, other, attempt2.id, "SPRECHEN", record=False)
            self._grade_open_parts(db, attempt2.id)
            wrong = exam.results(db, other, attempt2.id)
            self.assertEqual((wrong["total_score"], wrong["result_level"], wrong["passed"]), (0, "NICHT_BESTANDEN", False))
            self.assertEqual({s["type"]: s["score"] for s in wrong["sections"]}, {"LESEN": 0, "HOEREN": 0, "SCHREIBEN": 0, "SPRECHEN": 0})
            self.assertEqual((wrong["certificate"]["available"], wrong["certificate"]["reason"], wrong["certificate"]["item_id"]), (False, "NOT_PASSED", None))
            with self.assertRaises(HTTPException) as no_cert:  # a failed exam has no certificate, not even by guessing the id
                pdf_access.certificate_pdf(db, f"ga2:{attempt2.id}", other)
            self.assertEqual((no_cert.exception.status_code, no_cert.exception.detail), (404, "NO_CERTIFICATE_NOT_PASSED"))
            shop_other = next(i for i in catalog.catalog(db, other)["items"] if i["key"] == "product:goethe_a2")
            self.assertEqual(shop_other["status"], "OWNED")  # student b holds the Goethe A2 entitlement (added above)
            active = [a for a in catalog.my_products(db, other)["active"] if a["key"] == "product:goethe_a2"]
            self.assertEqual([(a["category"], a["href"], a["levels"], a["source"]) for a in active], [("GOETHE", "/vorbereitung/goethe-a2", ["A2"], SOURCE_PAYMENT)])

            # ---- the three pass conditions (Super Admin override of the raw parts, 0–20 each)
            def override(**raws):
                detail = None
                for section, raw in raws.items():
                    detail = exam.override_section(db, admin, attempt2.id, section.upper(), raw, "Test")
                return detail["total_score"], detail["result_level"], detail["passed"]

            # total 62 and written 50 are fine, but Sprechen 0 < 12 raw (15 points): not passed
            self.assertEqual(override(lesen=20, hoeren=20, schreiben=10, sprechen=0), (62, "NICHT_BESTANDEN", False))
            self.assertFalse(exam.results(db, other, attempt2.id)["certificate"]["available"])  # written 50 and total 62 are not enough alone
            self.assertEqual(override(sprechen=12), (77, "BEFRIEDIGEND", True))
            self.assertEqual(exam.results(db, other, attempt2.id)["certificate"]["available"], True)  # the override changed the result, so the certificate follows it
            # total 62 and Sprechen 20, but written only 30 raw = 37.5 < 45: not passed
            self.assertEqual(override(lesen=5, hoeren=5, schreiben=20, sprechen=20), (62, "NICHT_BESTANDEN", False))
            # exactly on the three limits: total 60, written 45, spoken 15
            self.assertEqual(override(lesen=10, hoeren=10, schreiben=16, sprechen=12), (60, "BESTANDEN", True))
            # one raw point below: 58.75 shows as 58 and is not passed
            self.assertEqual(override(schreiben=15), (58, "NICHT_BESTANDEN", False))
            self.assertEqual(exam.results(db, other, attempt2.id)["certificate"]["reason"], "NOT_PASSED")
            with self.assertRaises(HTTPException) as too_high:
                exam.override_section(db, admin, attempt2.id, "HOEREN", 21, "Test")
            self.assertEqual(too_high.exception.status_code, 422)
            self.assertEqual(len(exam.admin_attempts(db, level_ids=goethe.level_ids(db))), 2)
            self.assertEqual([t["attempts"] for t in exam.admin_tests(db, goethe.level_ids(db))[:2]], [1, 1])

    def test_flow_audio_token_is_bound_to_the_open_hoeren_section(self):
        from sqlalchemy import select

        from app.core.security.jwt import create_access_token
        from app.models.kompetenz import Kompetenz
        from app.models.mock_attempt_section import MockAttemptSection
        from app.models.model_test import ModelTest
        from app.models.user_entitlement import PRODUCT_GOETHE_A2, SOURCE_PAYMENT, UserEntitlement
        from app.services.mock_exam import multilevel_audio
        from app.services.mock_exam import multilevel_exam_service as exam
        from datetime import datetime, timezone

        with self.Session() as db:
            student, other, admin = self._users(db)
            tests = {t.sort_order: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id.in_(goethe.level_ids(db))))}
            third = tests[3]
            komp = db.scalar(select(Kompetenz).where(Kompetenz.model_test_id == third.id, Kompetenz.type == "HOEREN"))
            asyncio.run(multilevel_audio.attach_shared(db, third.id, self._fake_audio(db, admin, "a2-3.mp3").id, admin))
            third.status = "PUBLISHED"
            db.commit()
            db.add(UserEntitlement(user_id=student.id, product=PRODUCT_GOETHE_A2, source=SOURCE_PAYMENT, granted_at=datetime.now(timezone.utc)))
            db.commit()
            attempt = exam.start_attempt(db, student, third.id)
            exam.start_section(db, student, attempt.id, "HOEREN")
            paper = exam.section_paper(db, student, attempt.id, "HOEREN")
            url = paper["shared_audio"]["url"]
            token = url.split("token=")[1]
            path, content_type = multilevel_audio.stream_target_shared(db, komp.id, token)
            self.assertEqual((path.name, content_type), ("a2-3.mp3", "audio/mpeg"))
            # the same link of another student's account / without an attempt never works
            for claims in ({"user_id": str(other.id), "attempt_id": str(attempt.id)}, {"user_id": str(student.id)}, {"user_id": str(student.id), "attempt_id": str(uuid.uuid4())}):
                forged = create_access_token({"sub": str(komp.id), "purpose": multilevel_audio.SHARED_PURPOSE, **claims}, expires_minutes=5)
                with self.assertRaises(HTTPException) as refused:
                    multilevel_audio.stream_target_shared(db, komp.id, forged)
                self.assertEqual(refused.exception.status_code, 403, claims)
            # closing the section (hand in) ends the audio: the copied link is useless afterwards
            exam.submit_section(db, student, attempt.id, "HOEREN")
            with self.assertRaises(HTTPException) as closed:
                multilevel_audio.stream_target_shared(db, komp.id, token)
            self.assertEqual((closed.exception.status_code, closed.exception.detail), (403, "AUDIO_SECTION_CLOSED"))
            section = db.scalar(select(MockAttemptSection).where(MockAttemptSection.attempt_id == attempt.id, MockAttemptSection.section_type == "HOEREN"))
            self.assertIsNotNone(section)


if __name__ == "__main__":
    unittest.main()
