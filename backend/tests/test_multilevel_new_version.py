"""Script multilevel_new_version (Modelltest 2-10 replaced by new versions) and the CANCELLED attempt status, against PostgreSQL
(VIZU_WB_TEST_DB_URL). The "old" tests are built from changed copies of the data files: old versions are archived with everything they hold,
finished results stay exactly as they were, running attempts of the replaced tests are cancelled (an attempt that only ran out of time is
graded), Modelltest 1 is untouched, 2-6 keep Lesen / Schreiben / Sprechen (with keys and images), 7-10 get the Lesen keys, and a second run
changes nothing."""

import copy
import os
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
AUDIT = ("multilevel_new_version", "multilevel_answer_keys")


def _old_doc(doc: dict) -> dict:
    """What the database held before: Modelltest 1 as it is, 2-6 with another (shorter) Hören, 7-10 other texts and no Hören."""
    old = copy.deepcopy(doc)
    n = old["number"]
    if n == 1:
        return old
    old["source_pdf"] = f"Multilevel Mock Variant {n}.pdf" if n <= 6 else None
    for k in old["kompetenzen"]:
        if k["type"] == "HOEREN":
            k["teile"] = k["teile"][:4] if n <= 6 else []
            for t in k["teile"]:
                for q in t["questions"]:
                    q["text"] = f"alt {q['no']}"
        elif n > 6:
            for t in k["teile"]:
                t["text"] = "alt " + (t.get("text") or "")
                t.pop("image", None)
    return old


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestNewVersions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.user import User
        from app.models.user_entitlement import PRODUCT_MULTILEVEL_PREMIUM, UserEntitlement
        from app.services.mock_exam import multilevel_service as ml

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        if db.scalar(select(MockExamLevel).where(MockExamLevel.title == ml.LEVEL_TITLE)):
            db.close()
            raise unittest.SkipTest("the test database already holds a Multilevel level")
        cls.audit_before = set(db.scalars(select(AuditLog.id).where(AuditLog.action.in_(AUDIT))))
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.patches = [patch.object(type(ml.SOURCES), "ROOT", root / "sources"), patch.object(ml.LocalStorage, "ROOT", root / "uploads")]
        for p in cls.patches:
            p.start()
        cls.docs = {d["number"]: d for d in ml.load_docs()}
        cls.pdf_dir = root / "pdfs"
        cls.pdf_dir.mkdir()
        (cls.pdf_dir / cls.docs[2]["source_pdf"]).write_bytes(b"%PDF-1.4\n% test")
        tag = uuid.uuid4().hex[:6]
        users = []
        for name, role in (("s", "STUDENT"), ("a", "SUPER_ADMIN")):
            u = User(email=f"mlv-{name}-{tag}@test.local", username=f"mlv_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                     is_superuser=False, role=role, is_banned=False, preferred_language="uz")
            db.add(u)
            users.append(u)
        db.flush()
        db.add(UserEntitlement(user_id=users[0].id, product=PRODUCT_MULTILEVEL_PREMIUM, source="PAYMENT", granted_at=datetime.now(timezone.utc)))
        provider = CertificationProvider(name=f"MLV {tag}", code=f"MLV{tag}", is_active=True)
        db.add(provider)
        db.flush()
        from app.scripts.multilevel_new_version import PREVIOUS_LEVEL_DESCRIPTION

        level = MockExamLevel(provider_id=provider.id, level="B1–C1", title=ml.LEVEL_TITLE, description=PREVIOUS_LEVEL_DESCRIPTION, is_active=True)
        db.add(level)
        db.flush()
        cls.old_ids = {}
        for number, doc in cls.docs.items():
            old = _old_doc(doc)
            test = ml._create_test(db, level, old, ml.DATA_DIR)
            ml._store_sources(test, old, None)
            test.status = "PUBLISHED" if number <= 6 else "DRAFT"
            cls.old_ids[number] = test.id
        db.commit()
        cls.user_ids, cls.provider_id, cls.level_id = [u.id for u in users], provider.id, level.id
        db.close()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.execute(delete(AuditLog).where(AuditLog.action.in_(AUDIT), AuditLog.id.not_in(cls.audit_before)))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(cls.user_ids)))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.commit()
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    def questions(self, db, test_id, section):
        from app.services.mock_exam import multilevel_keys as k

        return [q for q, _ in k._questions(db, test_id, section)]

    def sections(self, db, attempt):
        from app.services.mock_exam import multilevel_exam_service as exam

        return exam._sections(db, attempt)

    def refused(self, code, call, *args, **kwargs):
        with self.assertRaises(HTTPException) as ctx:
            call(*args, **kwargs)
        self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (409, code))

    def test_new_versions_keep_results_and_cancel_running_attempts(self):
        from sqlalchemy import func, select

        from app.models.certification_provider import CertificationProvider
        from app.models.mock_attempt_section import MockAttemptSection
        from app.models.mock_exam_level import MockExamLevel
        from app.models.mock_question_answer import MockQuestionAnswer
        from app.models.mock_test_attempt import MockTestAttempt
        from app.models.mock_writing_submission import MockWritingSubmission
        from app.models.model_test import ModelTest
        from app.models.user import User
        from app.scripts import multilevel_lesen_keys as lesen_script
        from app.scripts import multilevel_new_version as script
        from app.services.mock_exam import multilevel_audio as ml_audio
        from app.services.mock_exam import multilevel_exam_service as exam
        from app.services.mock_exam import multilevel_keys as k
        from app.services.mock_exam import multilevel_service as ml

        old = self.old_ids
        with self.Session() as db:
            student, admin = (db.get(User, i) for i in self.user_ids)
            # an admin's own Lesen key on the old Modelltest 2 must be carried over
            k.apply_keys(db, None, old[2], "LESEN", {6: "c"}, source="test")

            def writing_task(attempt_id):
                return exam.section_paper(db, student, attempt_id, "SCHREIBEN")["teile"][0]["writing_task"]["id"]

            done = exam.start_attempt(db, student, old[2])  # finished before the change
            exam.start_section(db, student, done.id, "LESEN")
            q = self.questions(db, old[2], "LESEN")[5]
            exam.save_answer(db, student, done.id, "LESEN", q.id, [q.options[2].id])
            exam.finish_attempt(db, student, done.id)
            result_before = exam.results(db, student, done.id)

            running = exam.start_attempt(db, student, old[2])  # running: Lesen handed in, Schreiben open with a text
            exam.start_section(db, student, running.id, "LESEN")
            exam.save_answer(db, student, running.id, "LESEN", q.id, [q.options[0].id])
            exam.submit_section(db, student, running.id, "LESEN")
            exam.start_section(db, student, running.id, "SCHREIBEN")
            exam.save_writing(db, student, running.id, writing_task(running.id), "Mein Text bleibt gespeichert.")

            timed_out = exam.start_attempt(db, student, old[3])  # every section started, the last deadline passed
            for section in ("LESEN", "HOEREN", "SCHREIBEN"):
                exam.start_section(db, student, timed_out.id, section)
                exam.submit_section(db, student, timed_out.id, section)
            exam.start_section(db, student, timed_out.id, "SPRECHEN")
            s = self.sections(db, timed_out)["SPRECHEN"]
            s.deadline_at = datetime.now(timezone.utc) - timedelta(minutes=5)
            db.commit()

            waiting = exam.start_attempt(db, student, old[4])  # Schreiben handed in and waiting for the AI
            exam.start_section(db, student, waiting.id, "SCHREIBEN")
            exam.save_writing(db, student, waiting.id, writing_task(waiting.id), "Ich warte auf die Bewertung.")
            exam.submit_section(db, student, waiting.id, "SCHREIBEN")
            self.assertEqual(self.sections(db, waiting)["SCHREIBEN"].ai_status, "PENDING")

            on_first = exam.start_attempt(db, student, old[1])  # Modelltest 1 does not change
            ids = {"done": done.id, "running": running.id, "timed_out": timed_out.id, "waiting": waiting.id, "on_first": on_first.id}
            answers_before = db.scalar(select(func.count()).select_from(MockQuestionAnswer))

        with self.Session() as db:
            plan = script.build_plan(db, self.pdf_dir)
            self.assertEqual([(i["number"], i["action"]) for i in plan["items"]], [(n, "new-version") for n in range(2, 11)])
            by = {i["number"]: i for i in plan["items"]}
            self.assertEqual((by[2]["running"], by[2]["finished_attempts"], by[3]["running_finished_by_time"], by[4]["running"]), (1, 1, 1, 1))
            self.assertTrue(by[2]["source_pdf_found"])
            self.assertEqual(db.scalar(select(func.count()).select_from(ModelTest).where(ModelTest.level_id == self.level_id)), 10)  # plan: read-only
            with self.assertRaises(RuntimeError):
                script.apply_plan(db, "wrongplanid0", self.pdf_dir)
            report = script.apply_plan(db, plan["plan_id"], self.pdf_dir)
            self.assertEqual([v["number"] for v in report["versions"]], list(range(2, 11)))
            self.assertEqual(sorted(c["attempt"] for c in report["cancelled"]), sorted(str(ids[x]) for x in ("running", "waiting")))
            self.assertEqual([c["attempt"] for c in report["finished_by_time"]], [str(ids["timed_out"])])

        with self.Session() as db:
            student, admin = (db.get(User, i) for i in self.user_ids)
            tests = {t.id: t for t in db.scalars(select(ModelTest).where(ModelTest.level_id == self.level_id))}
            self.assertEqual(len(tests), 19)  # nothing deleted
            new = {t.sort_order: t for t in tests.values() if t.status != "ARCHIVED"}
            self.assertEqual(sorted(new), list(range(1, 11)))
            self.assertEqual((new[1].id, new[1].status), (old[1], "PUBLISHED"))
            for n in range(2, 11):
                self.assertEqual((tests[old[n]].title, tests[old[n]].status), (f"Modelltest {n} (alte Version)", "ARCHIVED"), n)
                self.assertEqual((new[n].title, new[n].status), (f"Modelltest {n}", "DRAFT"), n)
                self.assertNotEqual(new[n].id, old[n])
                hoeren = self.questions(db, new[n].id, "HOEREN")
                self.assertEqual(len(hoeren), 35, n)
                self.assertFalse(any(o.is_correct for q in hoeren for o in q.options), n)
                readiness = ml.readiness(db, new[n].id)
                self.assertEqual((len(readiness["missing_audio"]), readiness["missing_sections"]), (6, []), n)
                self.assertTrue(ml.source_info(db, new[n].id)["has_source_pdf"], n)
            self.assertEqual(db.get(MockExamLevel, self.level_id).description, ml.LEVEL_DESCRIPTION)

            # 2-6: Lesen / Schreiben / Sprechen copied from the old test (admin key included), as new rows
            before, after = self.questions(db, old[2], "LESEN"), self.questions(db, new[2].id, "LESEN")
            self.assertEqual([(q.question_text, q.answer_key, [(o.option_text, o.is_correct) for o in q.options]) for q in before],
                             [(q.question_text, q.answer_key, [(o.option_text, o.is_correct) for o in q.options]) for q in after])
            self.assertFalse({q.id for q in before} & {q.id for q in after})
            self.assertEqual(after[5].answer_key, "c")
            old_paper, new_paper = (exam._paper(db, exam._kompetenzen(db, t)["SPRECHEN"]) for t in (old[5], new[5].id))
            strip = lambda paper: [(t["title"], t["speaking_task"]["task_text"], t["speaking_task"]["image_url"]) for t in paper]
            self.assertEqual(strip(old_paper), strip(new_paper))
            # 7-10: everything from the data files, Lesen keys set
            for n in range(7, 11):
                letters, _errors = lesen_script.entries_of(lesen_script.load_data()["tests"][str(n)])
                table = k.key_table(db, new[n].id, "LESEN")
                self.assertEqual({i["number"]: i["answer"] for i in table["items"]}, letters, n)
                self.assertFalse(self.questions(db, new[n].id, "LESEN")[0].question_text.startswith("alt"))

            # the finished result is exactly what it was, on the old paper
            result = exam.results(db, student, ids["done"])
            self.assertEqual(result["title"], "Modelltest 2 (alte Version)")
            for key in ("status", "total_score", "max_score", "result_level", "final_score"):
                self.assertEqual(result[key], result_before[key], key)
            self.assertEqual(result["sections"], result_before["sections"])
            self.assertEqual(db.scalar(select(func.count()).select_from(MockQuestionAnswer)), answers_before)

            running = db.get(MockTestAttempt, ids["running"])
            secs = self.sections(db, running)
            self.assertEqual((running.status, running.total_score), ("CANCELLED", None))
            self.assertEqual((secs["LESEN"].status, secs["SCHREIBEN"].status, secs["SCHREIBEN"].ai_status, secs["SCHREIBEN"].score),
                             ("SUBMITTED", "EXPIRED", None, None))
            self.assertEqual(db.scalar(select(MockWritingSubmission.answer_text).where(MockWritingSubmission.attempt_id == running.id)),
                             "Mein Text bleibt gespeichert.")
            waiting = db.get(MockTestAttempt, ids["waiting"])
            self.assertEqual((waiting.status, self.sections(db, waiting)["SCHREIBEN"].ai_status), ("CANCELLED", None))
            finished = db.get(MockTestAttempt, ids["timed_out"])
            self.assertIn(finished.status, ("SUBMITTED", "GRADED"))
            self.assertEqual(self.sections(db, finished)["SPRECHEN"].status, "EXPIRED")
            self.assertEqual(db.get(MockTestAttempt, ids["on_first"]).status, "IN_PROGRESS")

            # a cancelled attempt: visible as such, no result, nothing can be started, saved or graded
            view = exam.attempt_view(db, student, running.id)
            self.assertEqual((view["status"], view["finished"], any(x["can_start"] for x in view["sections"])), ("CANCELLED", True, False))
            self.refused("ATTEMPT_CANCELLED", exam.results, db, student, running.id)
            self.refused("ATTEMPT_CANCELLED", exam.start_section, db, student, running.id, "HOEREN")
            self.refused("SECTION_CLOSED", exam.save_answer, db, student, running.id, "SCHREIBEN", uuid.uuid4(), [])
            self.refused("ATTEMPT_CANCELLED", exam.override_section, db, admin, running.id, "LESEN", 40, "Testgrund")
            self.assertFalse(exam.rescore_attempt(db, db.get(MockTestAttempt, running.id), exam.get_settings(db)))
            self.assertEqual(exam.finish_attempt(db, student, running.id)["status"], "CANCELLED")
            self.assertEqual({a["attempt_id"] for a in exam.history(db, student)}, {ids["done"], ids["timed_out"], ids["on_first"]})
            self.assertEqual(exam.statistics(db)["attempts"], 3)

            listed = exam.list_exams(db, student)
            self.assertEqual([e["model_test_id"] for e in listed], [new[n].id for n in range(1, 11)])
            self.assertEqual({e["state"] for e in listed[1:]}, {"PREPARING"})
            with self.assertRaises(HTTPException) as ctx:
                exam.start_attempt(db, student, old[2])
            self.assertEqual(ctx.exception.status_code, 404)
            with patch.object(ml, "PROVIDER_CODE", db.get(CertificationProvider, self.provider_id).code):  # the audio page asks for NATIONAL
                overview = ml_audio.overview(db)
            self.assertEqual([t["model_test_id"] for t in overview["tests"]], [new[n].id for n in range(1, 11)])
            self.assertEqual(overview["total"], 6 * 10)  # the archived versions' slots are not listed
            self.assertEqual({i["number"]: i["model_test_id"] for i in lesen_script.build_plan(db)["items"]}, {n: str(new[n].id) for n in range(1, 11)})

            # again: nothing to do; an attempt that slipped in on an old version is cancelled by the next run
            plan = script.build_plan(db, self.pdf_dir)
            self.assertEqual({i["action"] for i in plan["items"]}, {"skip"})
            self.assertEqual(script.apply_plan(db, plan["plan_id"], self.pdf_dir)["versions"], [])
            late = MockTestAttempt(model_test_id=old[6], user_id=student.id, status="IN_PROGRESS", max_score=300)
            db.add(late)
            db.commit()
            plan = script.build_plan(db, self.pdf_dir)
            self.assertEqual({i["number"]: i["action"] for i in plan["items"]}[6], "cancel-leftover")
            report = script.apply_plan(db, plan["plan_id"], self.pdf_dir)
            self.assertEqual([c["attempt"] for c in report["cancelled"]], [str(late.id)])
            self.assertEqual(db.scalar(select(func.count()).select_from(ModelTest).where(ModelTest.level_id == self.level_id)), 19)
            self.assertEqual(db.scalar(select(func.count()).select_from(MockAttemptSection).where(MockAttemptSection.attempt_id == late.id)), 0)


if __name__ == "__main__":
    unittest.main()
