"""Goethe B1 Modelltests (2026-12-26): the scoring of the owner's book (four modules of 100, passed from 60, Lesen / Hören right ÷ 30 × 100) and the AI rules
(pure), the ten Modelltests read from the PDF (600 keyed questions, private data files), route auth, and against PostgreSQL (VIZU_WB_TEST_DB_URL) the full
flow: import (plan → apply, a re-run changes nothing), the paper never shows keys or transcripts, the one-time audio bound to the student's own open Hören
section, access (Modelltest 1 one free attempt, 2–10 paid), an all-correct and an all-wrong exam, the module certificate. The AI is never called."""

import asyncio
import io
import os
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from app.scripts import goethe_b1_text_fix as text_fix
from app.services.mock_exam import goethe_b1 as goethe
from app.services.mock_exam import goethe_b1_import as importer
from app.services.mock_exam import multilevel_ai as ai

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
LONG = "Liebe Anna, " + "ich wohne jetzt in einer neuen Wohnung und möchte dich bald einladen, weil der Park schön ist. " * 6
MODULES = ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")


class TestScoring(unittest.TestCase):
    def test_lesen_hoeren_points(self):
        self.assertEqual([goethe.auto_score(n, 30) for n in (0, 1, 17, 18, 29, 30)], [0, 3, 57, 60, 97, 100])
        self.assertEqual((goethe.section_passed("LESEN", 57), goethe.section_passed("LESEN", 60), goethe.section_passed("LESEN", None)), (False, True, None))
        self.assertEqual(goethe.pass_rule(), {"module": 60, "module_max": 100, "items": 30, "items_needed": 18})

    def test_total_grade_and_pass(self):
        all60 = {m: 60 for m in MODULES}
        self.assertEqual((goethe.total(all60), goethe.exam_ok(all60)), (60, True))
        self.assertEqual(goethe.total({"LESEN": 60, "HOEREN": 60, "SCHREIBEN": 60, "SPRECHEN": 59}), 59)  # rounded down
        self.assertFalse(goethe.exam_ok({"LESEN": 100, "HOEREN": 100, "SCHREIBEN": 100, "SPRECHEN": 59}))  # every module must be passed
        self.assertFalse(goethe.exam_ok(all60, {m: m != "SPRECHEN" for m in MODULES}))  # … and opened
        for points, name in ((100, "SEHR_GUT"), (90, "SEHR_GUT"), (89, "GUT"), (80, "GUT"), (79, "BEFRIEDIGEND"), (70, "BEFRIEDIGEND"), (69, "AUSREICHEND"),
                             (60, "AUSREICHEND"), (59, "NICHT_BESTANDEN")):
            self.assertEqual(goethe.grade(points), name, points)
        self.assertEqual(goethe.grade(95, all_passed=False), "NICHT_BESTANDEN")

    def _parts(self, **answers):
        return [{"key": k, "title": t, "task": "t", "answer": answers.get(f"a{k}", LONG)} for k, t in goethe.SCHREIBEN_TASKS]

    def _raw(self, **change):
        full = {"1": {"erfuellung": 10, "kohaerenz": 10, "wortschatz": 10, "strukturen": 10}, "2": {"erfuellung": 10, "kohaerenz": 10, "wortschatz": 10, "strukturen": 10},
                "3": {"erfuellung": 5, "kohaerenz": 5, "wortschatz": 5, "strukturen": 5}}
        return {"tasks": [{"task": k, "explanation": "ok"} | v | change.get(f"t{k}", {}) for k, v in full.items()]}

    def test_schreiben_rules(self):
        self.assertEqual(goethe.validate_schreiben(self._raw(), self._parts())["raw"], 100)
        self.assertEqual([goethe.erfuellung_cap(w, 80, 10) for w in (0, 1, 27, 28, 39, 40, 59, 60, 200)], [0, 2, 2, 5, 5, 7, 7, 10, 10])
        short = goethe.validate_schreiben(self._raw(), self._parts(a1="Hallo Anna ich komme nicht"))  # 5 of about 80 words: Erfüllung capped at 2
        self.assertEqual(short["teile"][0]["score"], 32)
        self.assertTrue(short["normalization"])
        empty = goethe.validate_schreiben(self._raw(), self._parts(a3="  "))
        self.assertEqual((empty["raw"], empty["teile"][2]["answered"], empty["teile"][2]["max"]), (80, False, 20))
        self.assertEqual(goethe.validate_schreiben(None, self._parts(a1="", a2="", a3=""))["raw"], 0)
        self.assertEqual(goethe.validate_schreiben(self._raw(t1={"erfuellung": 0}), self._parts())["raw"], 60)  # off topic: the whole task is 0
        for bad in (self._raw(t3={"kohaerenz": 6}), {"tasks": self._raw()["tasks"][:2]}, "x"):
            with self.assertRaises(ai.InvalidAIResult):
                goethe.validate_schreiben(bad, self._parts())

    def test_sprechen_rules(self):
        heard = {"pronunciation": "gut", "intelligibility": "gut", "fluency": "gut"}
        parts = [{"key": k, "title": t, "submission": object(), "transcript": "Ich heiße Ali.", "observations": heard} for k, t in goethe.SPRECHEN_TASKS]
        answer = {"aussprache": 16, "tasks": [{"task": "1", "score": 28}, {"task": "2", "score": 40}, {"task": "3", "score": 16}]}
        result = goethe.validate_sprechen(answer, parts)
        self.assertEqual((result["raw"], result["raw_max"], result["needs_admin"], [t["max"] for t in result["teile"]]), (100, 100, False, [28, 40, 16, 16]))
        parts[1] |= {"transcript": "", "submission": None}  # Teil 2 not recorded: 0 of 40
        self.assertEqual(goethe.validate_sprechen(answer, parts)["raw"], 60)
        parts[0] |= {"observations": None}  # nobody heard it: Aussprache is not judged, the Super Admin decides
        result = goethe.validate_sprechen(answer, parts)
        self.assertEqual((result["raw"], result["needs_admin"]), (44, True))
        silent = [{"key": k, "title": t, "submission": None, "transcript": "", "observations": None} for k, t in goethe.SPRECHEN_TASKS]
        self.assertEqual(goethe.validate_sprechen(None, silent)["raw"], 0)
        for bad in ({"aussprache": 5, "tasks": [{"task": "1", "score": 29}]}, {"aussprache": 5, "tasks": []}):
            with self.assertRaises(ai.InvalidAIResult):
                goethe.validate_sprechen(bad, [p | {"transcript": "x", "observations": heard} for p in silent])


class TestCertificate(unittest.TestCase):
    """One certificate per attempt with at least one passed module — pure rules + PDF, no database."""

    def _attempt(self, **kw):
        base = {"id": uuid.uuid4(), "status": "GRADED", "result_rule": "GB1", "total_score": 75, "result_level": "BEFRIEDIGEND",
                "submitted_at": datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc), "started_at": datetime(2026, 12, 26, 8, 0, tzinfo=timezone.utc)}
        return SimpleNamespace(**(base | kw))

    def test_availability(self):
        from app.services.mock_exam import goethe_b1_certificate as cert

        def secs(*scores):
            return {m: SimpleNamespace(score=s) for m, s in zip(MODULES, scores)}

        a = self._attempt()
        self.assertEqual(cert.view(a, secs(60, 0, 0, 0))["available"], True)
        self.assertEqual(cert.view(a, secs(59, 59, 59, 59))["reason"], "NOT_PASSED")
        self.assertEqual(cert.view(self._attempt(status="SUBMITTED", total_score=None), secs(90, 90, 90, 90))["reason"], "NOT_GRADED")
        self.assertEqual(cert.view(self._attempt(result_rule="GA2"), secs(90, 90, 90, 90))["reason"], "NOT_GRADED")
        self.assertRegex(cert.certificate_number(a), r"^VIZU-GB1-2026-[0-9A-F]{10}$")

    def test_pdf(self):
        from app.services.mock_exam import goethe_b1_certificate as cert
        from app.services.mock_exam.goethe_a1_certificate import CertificateData

        a = self._attempt()
        for all_passed, parts in ((True, (("Hören", 80.0, 100), ("Lesen", 77.0, 100), ("Schreiben", 70.0, 100), ("Sprechen", 75.0, 100))), (False, (("Lesen", 60.0, 100),))):
            data = CertificateData(student_name="Test Student", test_title="Modelltest 3", total=75, grade="befriedigend", parts=parts,
                                   exam_date=a.submitted_at, certificate_number=cert.certificate_number(a), level="B1", all_passed=all_passed)
            response = cert.certificate_pdf_response(data)
            self.assertEqual((response.media_type, response.body[:4], response.headers["cache-control"]), ("application/pdf", b"%PDF", "private, no-store"))
            self.assertIn("Goethe-B1-VIZU-GB1-2026-", response.headers["content-disposition"])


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
                self.assertEqual([q["no"] for q in questions], list(range(1, 31)), (t["number"], section))
                self.assertTrue(all(sum(c for _, c in q["options"]) == 1 for q in questions), (t["number"], section))
                correct_total += len(questions)
            self.assertEqual([len(q["options"]) for q in built["LESEN"]["teile"][3]["questions"]], [11] * 7)  # A–J and 0
            self.assertEqual([len(q["options"]) for q in built["HOEREN"]["teile"][3]["questions"]], [3] * 8)  # Moderation / two guests
            self.assertTrue(all(teil["transcript"] for teil in built["HOEREN"]["teile"]))
            self.assertEqual([x["words"] for x in built["SCHREIBEN"]["teile"]], [80, 80, 40])
            self.assertEqual(len(built["SPRECHEN"]["teile"]), 3)
        self.assertEqual(correct_total, 600)
        self.assertNotIn(text_fix.OLD, str(doc))  # the grammar slip of the book (Modelltest 7, Lesen Teil 4) is corrected
        self.assertIn(text_fix.NEW, doc["tests"][6]["lesen"]["teil4"]["instructions"])

    def test_data_is_not_public(self):
        self.assertNotIn("public", importer.DATA_DIR.parts)
        self.assertEqual(len(list((importer.DATA_DIR / "images").glob("*.png"))), 20)

    def test_a_broken_file_is_refused(self):
        doc = importer.load_doc()
        doc["tests"][0]["lesen"]["teil1"]["items"][0]["answer"] = "z"
        doc["tests"][1]["lesen"]["teil3"]["items"][0]["answer"] = doc["tests"][1]["lesen"]["teil3"]["example"]["answer"]
        doc["credits"] = "other"
        self.assertEqual(len(importer.validate(doc)), 3)


class TestRoutesAuth(unittest.TestCase):
    def test_401_403(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        urls = ["/api/v1/goethe-b1/exams", "/api/v1/goethe-b1/history", "/api/v1/goethe-b1/info", "/api/v1/admin/goethe-b1/tests", "/api/v1/admin/goethe-b1/attempts",
                "/api/v1/vizu-pay/goethe-b1", "/api/v1/vizu-pay/goethe-b1/quote"]
        for url in urls:
            self.assertEqual(client.get(url).status_code, 401, url)
        self.assertEqual(client.post("/api/v1/vizu-pay/goethe-b1/orders").status_code, 401)
        for role, forbidden in (("STUDENT", urls[3:5]), ("TEACHER", urls[4:5]), ("SUPPORT", urls[4:5])):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role)
            try:
                for url in forbidden:
                    self.assertEqual(client.get(url).status_code, 403, (role, url))
            finally:
                app.dependency_overrides.pop(get_current_user, None)


class TestAdminGradeSchema(unittest.TestCase):
    def test_the_endpoint_accepts_the_b1_scale(self):
        # the request schema must let 0-100 through; override_section then refuses a score above the maximum of the exam of the attempt
        from pydantic import ValidationError

        from app.api.mock_exam.multilevel_exam_router import GradeIn

        self.assertEqual(GradeIn(score=100, reason="Test").score, 100)
        with self.assertRaises(ValidationError):
            GradeIn(score=101, reason="Test")


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestGoetheB1Flow(unittest.TestCase):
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
        level = db.scalar(select(MockExamLevel).where(MockExamLevel.provider_id == provider.id, MockExamLevel.level == "B1"))
        if level is not None and db.scalar(select(func.count()).select_from(ModelTest).where(ModelTest.level_id == level.id)):
            db.close()
            raise unittest.SkipTest("the test database already holds Goethe B1 Modelltests")
        cls.created_level = level is None
        tag = uuid.uuid4().hex[:6]
        users = []
        for name, role in (("a", "STUDENT"), ("b", "STUDENT"), ("s", "SUPER_ADMIN")):
            u = User(email=f"gb1-{name}-{tag}@test.local", username=f"gb1_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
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
        from sqlalchemy import delete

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

    def _fake_audio(self, db, admin, name: str, minutes: float = 20.0):
        from app.models.audio_file import AudioFile

        path = self.root / "listening" / name
        path.write_bytes(b"ID3" + b"\x00" * 2000)
        audio = AudioFile(storage_path=name, kind="ORIGINAL", original_name=name, content_type="audio/mpeg", size_bytes=path.stat().st_size,
                          duration_ms=int(minutes * 60000), sha256=uuid.uuid4().hex + uuid.uuid4().hex, created_by_id=admin.id)
        db.add(audio)
        db.commit()
        return audio

    def _run_section(self, db, student, attempt_id, section, correct: int = 0, text: str = "", record: bool = False):
        from starlette.datastructures import Headers, UploadFile

        from app.models.mock_question import MockQuestion
        from app.services.mock_exam import multilevel_exam_service as exam

        exam.start_section(db, student, attempt_id, section)
        paper = exam.section_paper(db, student, attempt_id, section)
        text_of_paper = repr(paper)
        for secret in ("is_correct", "transcript", "explanation"):
            self.assertNotIn(secret, text_of_paper)
        self.assertEqual(paper["format"], "GOETHE_B1")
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
            if "Sprechen moduli" in prompt:
                return {"aussprache": 12, "tasks": [{"task": "1", "score": 20}, {"task": "2", "score": 30}, {"task": "3", "score": 12}]}, "mock"
            values = {"erfuellung": 10, "kohaerenz": 8, "wortschatz": 8, "strukturen": 8}
            small = {"erfuellung": 5, "kohaerenz": 4, "wortschatz": 4, "strukturen": 4}
            return {"tasks": [{"task": "1"} | values, {"task": "2"} | values, {"task": "3"} | small], "summary": "ok"}, "mock"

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
        from app.models.teil import Teil
        from app.models.user_entitlement import PRODUCT_GOETHE_B1, SOURCE_PAYMENT, UserEntitlement
        from app.services.certificate import pdf_access, registry
        from app.services.coin import catalog
        from app.services.mock_exam import multilevel_audio, multilevel_service
        from app.services.mock_exam import multilevel_exam_service as exam
        from app.services.vizu_pay import access

        with self.Session() as db:
            student, other, admin = self._users(db)

            # ---- import: plan → apply, nothing changes on a second run
            plan = importer.plan(db)
            self.assertEqual([i["action"] for i in plan["items"]], ["create"] * 10)
            with self.assertRaises(RuntimeError):
                importer.apply(db, "wrong")
            self.assertEqual(importer.apply(db, plan["plan_id"])["filled"], list(range(1, 11)))
            self.assertEqual([i["action"] for i in importer.plan(db)["items"]], ["skip"] * 10)
            # ---- the one-text correction script: finds only a test that still has the old wording
            self.assertEqual(text_fix.plan(db)["items"], [])
            teil = db.scalar(select(Teil).where(Teil.instructions.contains(text_fix.NEW)))
            teil.instructions = teil.instructions.replace(text_fix.NEW, text_fix.OLD)
            db.commit()
            fix = text_fix.plan(db)
            self.assertEqual([i["teil_id"] for i in fix["items"]], [str(teil.id)])
            with self.assertRaises(RuntimeError):
                text_fix.apply(db, "wrong")
            self.assertEqual(text_fix.apply(db, fix["plan_id"])["changed"], 1)
            self.assertEqual(text_fix.plan(db)["items"], [])
            db.refresh(teil)
            self.assertIn(text_fix.NEW, teil.instructions)
            tests = {t.sort_order: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id.in_(goethe.level_ids(db))))}
            first, second = tests[1], tests[2]
            komps = {k.type: k for k in db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == first.id))}
            self.assertEqual({k: (v.total_points, v.duration_minutes) for k, v in komps.items()},
                             {"LESEN": (100, 65), "HOEREN": (100, 30), "SCHREIBEN": (100, 60), "SPRECHEN": (100, 30)})

            # ---- readiness: all 60 keys set, the audio is the one missing thing
            ready = multilevel_service.readiness(db, first.id)
            self.assertEqual((ready["questions"], ready["keys_set"], ready["missing_audio"], ready["publishable"], ready["missing_sections"]),
                             (60, 60, [multilevel_service.SHARED_AUDIO_MISSING], False, []))
            asyncio.run(multilevel_audio.attach_shared(db, first.id, self._fake_audio(db, admin, "b1-1.mp3", minutes=20.7).id, admin))
            asyncio.run(multilevel_audio.attach_shared(db, second.id, self._fake_audio(db, admin, "b1-2.mp3").id, admin))
            db.refresh(komps["HOEREN"])
            self.assertEqual(komps["HOEREN"].duration_minutes, 21 + 5)
            for t in (first, second):
                multilevel_service.assert_publishable(db, t.id)
                db.get(ModelTest, t.id).status = "PUBLISHED"
            db.commit()

            # ---- lists: own level only, Modelltest 1 free once, 2–10 locked
            cards = exam.list_exams(db, student, goethe.level_ids(db))
            self.assertEqual((len(cards), cards[0]["total_minutes"], cards[2]["state"]), (10, 65 + 26 + 60 + 30, "PREPARING"))
            self.assertEqual([c["is_locked"] for c in cards[:2]], [False, True])
            self.assertEqual(exam.list_exams(db, student), [])  # not in the Multilevel list
            with self.assertRaises(HTTPException) as locked:
                exam.start_attempt(db, student, second.id)
            self.assertEqual(locked.exception.status_code, 403)
            shop = next(i for i in catalog.catalog(db, student)["items"] if i["key"] == "product:goethe_b1")
            self.assertEqual((shop["category"], shop["level"], shop["price_uzs"], shop["status"]), ("GOETHE", "B1", 29000, "AVAILABLE"))

            # ---- everything right: Lesen / Hören 100, Schreiben / Sprechen by the (mocked) AI
            attempt = exam.start_attempt(db, student, first.id)
            paper = self._run_section(db, student, attempt.id, "HOEREN", correct=30)
            self.assertTrue(paper["shared_audio"]["once"])
            self._run_section(db, student, attempt.id, "LESEN", correct=18)
            self._run_section(db, student, attempt.id, "SCHREIBEN", text=LONG)
            self._run_section(db, student, attempt.id, "SPRECHEN", record=True)
            self.assertEqual(self._grade_open_parts(db, attempt.id), 2)
            result = exam.results(db, student, attempt.id)
            self.assertEqual({s["type"]: (s["score"], s["max"], s["passed"]) for s in result["sections"]},
                             {"LESEN": (60, 100, True), "HOEREN": (100, 100, True), "SCHREIBEN": (85, 100, True), "SPRECHEN": (74, 100, True)})
            self.assertEqual((result["status"], result["total_score"], result["max_score"], result["result_level"], result["passed"], result["exam"]),
                             ("GRADED", (60 + 100 + 85 + 74) // 4, 100, "BEFRIEDIGEND", True, "GOETHE_B1"))
            lesen = next(s for s in result["sections"] if s["type"] == "LESEN")
            self.assertEqual((lesen["raw_points"], lesen["raw_max"]), (18, 30))
            hoeren = next(s for s in result["sections"] if s["type"] == "HOEREN")
            self.assertEqual(len(hoeren["transcripts"]), 4)
            note = db.scalar(select(Notification).where(Notification.user_id == student.id).order_by(Notification.created_at.desc()))
            self.assertEqual(note.link_path, f"/vorbereitung/goethe-b1/ergebnis/{attempt.id}")

            # ---- certificate: the passed modules, only its owner (or staff)
            cert = result["certificate"]
            self.assertEqual((cert["available"], cert["level"], cert["item_id"]), (True, "B1", f"gb1:{attempt.id}"))
            pdf = pdf_access.certificate_pdf(db, cert["item_id"], student)
            self.assertEqual((pdf.media_type, pdf.body[:4]), ("application/pdf", b"%PDF"))
            with self.assertRaises(HTTPException) as nope:
                pdf_access.certificate_pdf(db, cert["item_id"], other)
            self.assertEqual(nope.exception.status_code, 404)
            mine = [i for i in registry.for_student(db, student)["items"] if i["id"].startswith("gb1:")]
            self.assertEqual([(i["level"], i["score_max"], i["certificate_number"]) for i in mine], [("B1", 100, cert["number"])])
            with self.assertRaises(HTTPException) as again:  # Modelltest 1: only the first attempt is free
                exam.start_attempt(db, student, first.id)
            self.assertEqual(again.exception.status_code, 403)
            with self.assertRaises(HTTPException) as foreign:
                exam.results(db, other, attempt.id)
            self.assertEqual(foreign.exception.status_code, 404)

            # ---- everything wrong / empty (student b, who bought the B1 tests): 0, not passed, no certificate
            db.add(UserEntitlement(user_id=other.id, product=PRODUCT_GOETHE_B1, source=SOURCE_PAYMENT, granted_at=datetime.now(timezone.utc)))
            db.commit()
            access._session_cache(other, "gb1_entitlement").clear()
            self.assertTrue(access.can_access_model_test(db.get(ModelTest, second.id), other))
            attempt2 = exam.start_attempt(db, other, second.id)
            self._run_section(db, other, attempt2.id, "LESEN", correct=0)
            self._run_section(db, other, attempt2.id, "HOEREN", correct=17)  # 57: one right answer short
            self._run_section(db, other, attempt2.id, "SCHREIBEN", text="")
            self._run_section(db, other, attempt2.id, "SPRECHEN", record=False)
            self._grade_open_parts(db, attempt2.id)
            wrong = exam.results(db, other, attempt2.id)
            self.assertEqual({s["type"]: s["score"] for s in wrong["sections"]}, {"LESEN": 0, "HOEREN": 57, "SCHREIBEN": 0, "SPRECHEN": 0})
            self.assertEqual((wrong["result_level"], wrong["passed"], wrong["certificate"]["reason"]), ("NICHT_BESTANDEN", False, "NOT_PASSED"))

            # ---- a Super Admin override of one module (0–100) makes that module pass: the certificate follows
            detail = exam.override_section(db, admin, attempt2.id, "SPRECHEN", 64, "Test")
            self.assertEqual((detail["result_level"], detail["certificate"]["available"]), ("NICHT_BESTANDEN", True))
            with self.assertRaises(HTTPException) as too_high:
                exam.override_section(db, admin, attempt2.id, "HOEREN", 101, "Test")
            self.assertEqual(too_high.exception.status_code, 422)
            self.assertEqual(len(exam.admin_attempts(db, level_ids=goethe.level_ids(db))), 2)

    def test_flow_audio_token_is_bound_to_the_open_hoeren_section(self):
        from sqlalchemy import select

        from app.core.security.jwt import create_access_token
        from app.models.kompetenz import Kompetenz
        from app.models.model_test import ModelTest
        from app.models.user_entitlement import PRODUCT_GOETHE_B1, SOURCE_PAYMENT, UserEntitlement
        from app.services.mock_exam import multilevel_audio
        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            student, other, admin = self._users(db)
            tests = {t.sort_order: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id.in_(goethe.level_ids(db))))}
            if not tests:  # this test may run before test_flow
                importer.apply(db, importer.plan(db)["plan_id"])
                tests = {t.sort_order: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id.in_(goethe.level_ids(db))))}
            third = tests[3]
            komp = db.scalar(select(Kompetenz).where(Kompetenz.model_test_id == third.id, Kompetenz.type == "HOEREN"))
            asyncio.run(multilevel_audio.attach_shared(db, third.id, self._fake_audio(db, admin, "b1-3.mp3").id, admin))
            third.status = "PUBLISHED"
            db.commit()
            db.add(UserEntitlement(user_id=student.id, product=PRODUCT_GOETHE_B1, source=SOURCE_PAYMENT, granted_at=datetime.now(timezone.utc)))
            db.commit()
            attempt = exam.start_attempt(db, student, third.id)
            exam.start_section(db, student, attempt.id, "HOEREN")
            url = exam.section_paper(db, student, attempt.id, "HOEREN")["shared_audio"]["url"]
            token = url.split("token=")[1]
            path, content_type = multilevel_audio.stream_target_shared(db, komp.id, token)
            self.assertEqual((path.name, content_type), ("b1-3.mp3", "audio/mpeg"))
            for claims in ({"user_id": str(other.id), "attempt_id": str(attempt.id)}, {"user_id": str(student.id)}):
                forged = create_access_token({"sub": str(komp.id), "purpose": multilevel_audio.SHARED_PURPOSE, **claims}, expires_minutes=5)
                with self.assertRaises(HTTPException) as refused:
                    multilevel_audio.stream_target_shared(db, komp.id, forged)
                self.assertEqual(refused.exception.status_code, 403, claims)
            exam.submit_section(db, student, attempt.id, "HOEREN")
            with self.assertRaises(HTTPException) as closed:
                multilevel_audio.stream_target_shared(db, komp.id, token)
            self.assertEqual((closed.exception.status_code, closed.exception.detail), (403, "AUDIO_SECTION_CLOSED"))


if __name__ == "__main__":
    unittest.main()
