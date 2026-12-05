"""Teacher Panel → Imtihonlar (owner 2026-12-05; app.services.teacher.exams, api/teacher/exams_router). Against PostgreSQL (VIZU_WB_TEST_DB_URL):
every exam type that exists is listed with its counts (Multilevel, Goethe A1, the VIZU level check) and nothing unavailable is shown as 0; the
filters / search / paging / tab counts; who may see what (a teacher only the students of their groups, the Super Admin all; outsiders get 404 for the
profile, the evaluation and the recording); the profile with the four sections and their Teile (answers, correct answers, points, maximum,
percentage, status, comment, evaluator); the Sprechen evaluation through the scoped entry; historical Sprechen results are marked, not converted; the
route guards (401 / 403)."""

import json
import os
import tempfile
import unittest
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")

MID = {"1.1": 4, "1.2": 3.5, "2": 5, "3": 5.5}  # raw 18.0 → 64


class TestRoutesGuard(unittest.TestCase):
    def test_401_403(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing
            self.skipTest("httpx not installed")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        urls = ["/api/v1/teacher/exams/overview", "/api/v1/teacher/exams/attempts?exam=vizu", f"/api/v1/teacher/exams/attempts/{uuid.uuid4()}",
                f"/api/v1/teacher/exams/recordings/{uuid.uuid4()}"]
        for url in urls:
            self.assertEqual(client.get(url).status_code, 401, url)
        self.assertEqual(client.post(f"/api/v1/teacher/exams/attempts/{uuid.uuid4()}/speaking-evaluation", json={"points": {}}).status_code, 401)
        for role in ("STUDENT", "SUPPORT", "ADMIN", "CONTENT_MANAGER"):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role, must_change_password=False)
            try:
                for url in urls:
                    self.assertEqual(client.get(url).status_code, 403, (role, url))
                self.assertEqual(client.post(f"/api/v1/teacher/exams/attempts/{uuid.uuid4()}/speaking-evaluation", json={"points": MID}).status_code, 403, role)
            finally:
                app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid.uuid4(), role="TEACHER", must_change_password=True)
        try:
            self.assertEqual(client.get(urls[0]).status_code, 403)  # an admin-made teacher must set an own password first
        finally:
            app.dependency_overrides.pop(get_current_user, None)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestTeacherExams(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.certification_provider import CertificationProvider
        from app.models.kompetenz import Kompetenz
        from app.models.listening_content import ListeningContent
        from app.models.mock_exam_level import MockExamLevel
        from app.models.mock_question import MockQuestion
        from app.models.mock_question_option import MockQuestionOption
        from app.models.model_test import ModelTest
        from app.models.reading_content import ReadingContent
        from app.models.speaking_task import SpeakingTask
        from app.models.study_group import StudyGroup, StudyGroupMember
        from app.models.teil import Teil
        from app.models.user import User
        from app.models.writing_task import WritingTask
        from app.services.mock_exam import multilevel_service

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        if db.scalar(select(MockExamLevel).where(MockExamLevel.title == multilevel_service.LEVEL_TITLE)):
            db.close()
            raise unittest.SkipTest("the test database already holds a Multilevel level")
        if db.scalar(select(CertificationProvider).where(CertificationProvider.code == "GOETHE")):
            db.close()
            raise unittest.SkipTest("the test database already holds the Goethe provider")
        tag = uuid.uuid4().hex[:6]
        cls.tag = tag
        users = {}
        for name, role, first, last in (("sa", "SUPER_ADMIN", "Ada", "Admin"), ("tcA", "TEACHER", "Anna", "Lehrer"), ("tcB", "TEACHER", "Bert", "Kollege"),
                                         ("tcC", "TEACHER", "Cora", "Leer"), ("stA", "STUDENT", "Sara", "Schüler"), ("stB", "STUDENT", "Sami", "Zweiter"),
                                         ("stAB", "STUDENT", "Tom", "Beide"), ("stN", "STUDENT", "Nora", "Niemand")):
            users[name] = User(email=f"te-{name.lower()}-{tag}@test.local", username=f"te_{name.lower()}_{tag}", password_hash="x", is_active=True, is_verified=True,
                               is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz", first_name=first, last_name=last)
            db.add(users[name])
        db.flush()
        now = datetime.now(timezone.utc)
        groups = {}
        for gname, teacher, members in (("A", "tcA", ("stA", "stAB")), ("B", "tcB", ("stB", "stAB"))):
            g = StudyGroup(name=f"TE {gname} {tag}", level="C1", teacher_id=users[teacher].id, status="active")
            db.add(g)
            db.flush()
            groups[gname] = g
            for m in members:
                db.add(StudyGroupMember(group_id=g.id, user_id=users[m].id, role="student", status="active", joined_at=now))
        provider = CertificationProvider(name=f"TE Multilevel {tag}", code=f"TE{tag}", is_active=True)
        goethe_provider = CertificationProvider(name=f"TE Goethe {tag}", code="GOETHE", is_active=True)
        db.add_all([provider, goethe_provider])
        db.flush()
        level = MockExamLevel(provider_id=provider.id, level="B1–C1", title=multilevel_service.LEVEL_TITLE, is_active=True)
        goethe_level = MockExamLevel(provider_id=goethe_provider.id, level="A1", title="Goethe A1", is_active=True)
        db.add_all([level, goethe_level])
        db.flush()
        test = ModelTest(level_id=level.id, title="Modelltest TE", status="PUBLISHED", sort_order=1)
        goethe_test = ModelTest(level_id=goethe_level.id, title="Goethe Test TE", status="PUBLISHED", sort_order=1)
        db.add_all([test, goethe_test])
        db.flush()
        cls.kompetenz, cls.teile, cls.tasks, cls.q = {}, {}, {}, {}
        structure = {"LESEN": ["Teil 1", "Teil 2"], "HOEREN": ["Teil 1"], "SCHREIBEN": ["Teil 1.1", "Teil 1.2", "Teil 2"],
                     "SPRECHEN": ["Teil 1.1", "Teil 1.2", "Teil 2", "Teil 3"]}
        for i, (kind, titles) in enumerate(structure.items(), start=1):
            k = Kompetenz(model_test_id=test.id, type=kind, title=kind.title(), total_points=0, duration_minutes=10, sort_order=i)
            db.add(k)
            db.flush()
            cls.kompetenz[kind] = k.id
            for n, title in enumerate(titles, start=1):
                teil = Teil(kompetenz_id=k.id, title=title, points=0, sort_order=n)
                db.add(teil)
                db.flush()
                cls.teile[(kind, title)] = teil.id
                if kind in ("LESEN", "HOEREN"):
                    content = (ReadingContent(teil_id=teil.id, content_type="TEXT", text="Text") if kind == "LESEN"
                               else ListeningContent(teil_id=teil.id, audio_url="/uploads/audio/x.mp3"))
                    db.add(content)
                    db.flush()
                    for j in (1, 2):
                        q = MockQuestion(reading_content_id=content.id if kind == "LESEN" else None, listening_content_id=content.id if kind == "HOEREN" else None,
                                         question_type="SINGLE_CHOICE", question_text=f"Frage {kind} {title} {j}", points=1, sort_order=j)
                        db.add(q)
                        db.flush()
                        opts = [MockQuestionOption(question_id=q.id, option_text=x, is_correct=x == "b", sort_order=o) for o, x in enumerate("ab", start=1)]
                        db.add_all(opts)
                        db.flush()
                        cls.q.setdefault(kind, []).append({"id": q.id, "teil": title, "wrong": opts[0].id, "right": opts[1].id})
                elif kind == "SCHREIBEN":
                    w = WritingTask(teil_id=teil.id, task_text=f"Aufgabe {title}", word_limit=60, points=0)
                    db.add(w)
                    db.flush()
                    cls.tasks[(kind, title)] = w.id
                else:
                    sp = SpeakingTask(teil_id=teil.id, task_text=f"Sprechaufgabe {title}")
                    db.add(sp)
                    db.flush()
                    cls.tasks[(kind, title)] = sp.id
        goethe_k = {}
        for i, kind in enumerate(("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"), start=1):
            k = Kompetenz(model_test_id=goethe_test.id, type=kind, title=kind.title(), total_points=0, duration_minutes=10, sort_order=i)
            db.add(k)
            db.flush()
            goethe_k[kind] = k.id
        db.commit()
        cls.level_id, cls.goethe_level_id, cls.test_id, cls.goethe_test_id = level.id, goethe_level.id, test.id, goethe_test.id
        cls.goethe_k = goethe_k
        cls.provider_ids = [provider.id, goethe_provider.id]
        cls.group_ids = [g.id for g in groups.values()]
        cls.user_ids = {k: u.id for k, u in users.items()}
        db.close()
        cls.tmp = tempfile.TemporaryDirectory()
        from app.services.mock_exam import multilevel_exam_service as exam

        cls.root_patch = patch.object(type(exam.speaking_storage), "ROOT", Path(cls.tmp.name))
        cls.root_patch.start()
        (Path(cls.tmp.name) / "rec").mkdir()
        (Path(cls.tmp.name) / "rec" / "a.webm").write_bytes(b"\x1aE\xdf\xa3" + b"\0" * 64)

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.lesson_skill import AiEvaluation
        from app.models.study_group import StudyGroup
        from app.models.user import User
        from app.models.vizu_multilevel_attempt import VizuMultilevelAttempt

        ids = list(cls.user_ids.values())
        with cls.Session() as db:
            db.execute(delete(VizuMultilevelAttempt).where(VizuMultilevelAttempt.user_id.in_(ids)))
            db.execute(delete(AiEvaluation).where(AiEvaluation.kind == "ML_SECTION", AiEvaluation.user_id.in_(ids)))
            db.execute(delete(StudyGroup).where(StudyGroup.id.in_(cls.group_ids)))
            db.execute(delete(CertificationProvider).where(CertificationProvider.id.in_(cls.provider_ids)))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in ids])))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_([str(i) for i in ids])))
            db.execute(delete(User).where(User.id.in_(ids)))
            db.commit()
        cls.root_patch.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    def tearDown(self):
        """Every test starts from an empty exam world: its attempts and VIZU rows are removed again."""
        from sqlalchemy import delete

        from app.models.lesson_skill import AiEvaluation
        from app.models.mock_test_attempt import MockTestAttempt
        from app.models.vizu_multilevel_attempt import VizuMultilevelAttempt

        ids = list(self.user_ids.values())
        with self.Session() as db:
            db.execute(delete(VizuMultilevelAttempt).where(VizuMultilevelAttempt.user_id.in_(ids)))
            db.execute(delete(AiEvaluation).where(AiEvaluation.kind == "ML_SECTION", AiEvaluation.user_id.in_(ids)))
            db.execute(delete(MockTestAttempt).where(MockTestAttempt.user_id.in_(ids)))
            db.commit()

    # ---- helpers
    def user(self, db, name):
        from app.models.user import User

        return db.get(User, self.user_ids[name])

    def make_attempt(self, db, who, *, minutes_ago=60, sprechen="PENDING", status="SUBMITTED", recordings=("Teil 1.1", "Teil 1.2", "Teil 2")):
        """A finished attempt: Lesen (3 of 4 right) + Hören (1 of 2 right, one unanswered) + Schreiben scored by the AI (three Teile), Sprechen:
        PENDING (waiting), LEGACY_AI (3-task result of the former scheme), MANUAL_TOTAL (a free score), EMPTY (nothing recorded, 0), OPEN."""
        from app.models.lesson_skill import AiEvaluation
        from app.models.mock_attempt_section import MockAttemptSection
        from app.models.mock_question_answer import MockQuestionAnswer
        from app.models.mock_speaking_submission import MockSpeakingSubmission
        from app.models.mock_test_attempt import MockTestAttempt
        from app.models.mock_writing_submission import MockWritingSubmission

        now = datetime.now(timezone.utc)
        started = now - timedelta(minutes=minutes_ago)
        a = MockTestAttempt(model_test_id=self.test_id, user_id=self.user_ids[who], status=status, started_at=started,
                            submitted_at=None if status == "IN_PROGRESS" else started + timedelta(minutes=50), time_spent_seconds=3000, max_score=300)
        db.add(a)
        db.flush()
        secs = {}
        for kind in ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"):
            open_ = status == "IN_PROGRESS" and kind in ("SCHREIBEN", "SPRECHEN") or (kind == "SPRECHEN" and sprechen == "OPEN")
            s = MockAttemptSection(attempt_id=a.id, kompetenz_id=self.kompetenz[kind], section_type=kind, status="OPEN" if open_ else "SUBMITTED",
                                   started_at=started, deadline_at=now + timedelta(hours=1) if open_ else started + timedelta(minutes=30),
                                   submitted_at=None if open_ else started + timedelta(minutes=30), duration_seconds=900)
            db.add(s)
            secs[kind] = s
        db.flush()
        if not (status == "IN_PROGRESS"):
            for kind, score, raw, raw_max in (("LESEN", 60, 3, 4), ("HOEREN", 55, 1, 2)):
                s = secs[kind]
                s.raw_points, s.raw_max, s.score, s.auto_score, s.score_source = raw, raw_max, score, score, "AUTO"
            answers = {"LESEN": [True, False, True, True], "HOEREN": [True, None]}
            for kind, flags in answers.items():
                for q, ok in zip(self.q[kind], flags):
                    if ok is None:
                        continue
                    db.add(MockQuestionAnswer(attempt_id=a.id, question_id=q["id"], answer_data=json.dumps([str(q["right"] if ok else q["wrong"])]),
                                              is_correct=ok, points_earned=1 if ok else 0))
            sch = secs["SCHREIBEN"]
            sch.score, sch.auto_score, sch.score_source, sch.ai_status, sch.ai_raw, sch.ai_raw_max, sch.ai_runs = 50, 50, "AI", "DONE", 24.0, 36.0, 1
            for title, text in (("Teil 1.1", "Ich habe keine Zeit."), ("Teil 1.2", "Sehr geehrte Damen und Herren."), ("Teil 2", "")):
                db.add(MockWritingSubmission(attempt_id=a.id, writing_task_id=self.tasks[("SCHREIBEN", title)], answer_text=text, word_count=len(text.split())))
            db.add(AiEvaluation(kind="ML_SECTION", submission_id=sch.id, user_id=self.user_ids[who], source="AI", status="SUCCEEDED", score=50, model="m",
                                result={"kind": "SCHREIBEN", "raw": 24.0, "raw_max": 36.0, "converted": 50, "max_converted": 75, "scale_version": "UZ",
                                        "teile": [{"teil": "1.1", "title": "Teil 1.1", "score": 4.0, "max": 5.0, "explanation": "klar"},
                                                  {"teil": "1.2", "title": "Teil 1.2", "score": 5.0, "max": 7.0, "explanation": "ok"},
                                                  {"teil": "2", "title": "Teil 2", "score": 15.0, "max": 24.0, "explanation": "kurz"}]}))
            sp = secs["SPRECHEN"]
            if sprechen != "OPEN":
                for n, title in enumerate(recordings):
                    db.add(MockSpeakingSubmission(attempt_id=a.id, speaking_task_id=self.tasks[("SPRECHEN", title)], audio_url="rec/a.webm",
                                                  transcript=f"Ich heiße Ali {n}."))
            if sprechen == "PENDING":
                sp.ai_status = "PENDING"
            elif sprechen == "LEGACY_AI":
                sp.score, sp.auto_score, sp.score_source, sp.ai_status, sp.ai_raw, sp.ai_raw_max, sp.ai_runs = 45, 45, "AI", "DONE", 11.5, 21.0, 1
                db.add(AiEvaluation(kind="ML_SECTION", submission_id=sp.id, user_id=self.user_ids[who], source="AI", status="SUCCEEDED", score=45, model="old",
                                    result={"kind": "SPRECHEN", "raw": 11.5, "raw_max": 21.0, "converted": 45, "max_converted": 75, "scale_version": "UZ",
                                            "teile": [{"teil": "1", "title": "Teil 1 (1.1 + 1.2)", "score": 6.5, "max": 7.0}, {"teil": "2", "title": "Teil 2", "score": 5.0, "max": 7.0},
                                                      {"teil": "3", "title": "Teil 3", "score": 0.0, "max": 7.0}]}))
            elif sprechen == "MANUAL_TOTAL":
                sp.score, sp.override_score, sp.score_source, sp.graded_by, sp.graded_at, sp.ai_status = 40, 40, "MANUAL", self.user_ids["sa"], now, "DONE"
            elif sprechen == "EMPTY":
                sp.score, sp.auto_score, sp.score_source = 0, 0, "AUTO"
        db.commit()
        if status != "IN_PROGRESS":
            from app.services.mock_exam import multilevel_exam_service as exam

            attempt = db.get(MockTestAttempt, a.id)
            exam._recompute(db, attempt, exam.get_settings(db))
            db.commit()
        return a.id

    def make_goethe_attempt(self, db, who):
        from app.models.mock_attempt_section import MockAttemptSection
        from app.models.mock_test_attempt import MockTestAttempt

        now = datetime.now(timezone.utc)
        a = MockTestAttempt(model_test_id=self.goethe_test_id, user_id=self.user_ids[who], status="GRADED", started_at=now - timedelta(minutes=90),
                            submitted_at=now - timedelta(minutes=30), total_score=45, max_score=60, result_level="GUT")
        db.add(a)
        db.flush()
        for kind, score in (("LESEN", 9), ("HOEREN", 8), ("SCHREIBEN", 10), ("SPRECHEN", 7)):
            db.add(MockAttemptSection(attempt_id=a.id, kompetenz_id=self.goethe_k[kind], section_type=kind, status="SUBMITTED", started_at=a.started_at,
                                      deadline_at=a.started_at + timedelta(minutes=20), submitted_at=a.started_at + timedelta(minutes=20), score=score,
                                      auto_score=score, score_source="AUTO" if kind in ("LESEN", "HOEREN") else "AI", duration_seconds=900))
        db.commit()
        return a.id

    def make_vizu(self, db, who, number, *, status="COMPLETED", result=None, schreiben=(90, None), sprechen=(None, None)):
        from app.models.vizu_multilevel_attempt import VizuMultilevelAttempt

        now = datetime.now(timezone.utc)
        v = VizuMultilevelAttempt(user_id=self.user_ids[who], attempt_number=number, status=status, started_at=now - timedelta(hours=3), result_score=result,
                                  completed_at=None if status == "IN_PROGRESS" else now - timedelta(hours=1),
                                  lesen_started_at=now - timedelta(hours=3), lesen_submitted_at=now - timedelta(hours=2), lesen_score=70, lesen_level="B1",
                                  hoeren_started_at=now - timedelta(hours=2), hoeren_submitted_at=now - timedelta(hours=1), hoeren_score=60.5, hoeren_level="A2",
                                  schreiben_started_at=now - timedelta(hours=1), schreiben_submitted_at=now - timedelta(minutes=50) if status == "COMPLETED" else None,
                                  schreiben_score=schreiben[0] if status == "COMPLETED" else None, schreiben_level="B1" if schreiben[0] else None,
                                  sprechen_started_at=now - timedelta(minutes=50), sprechen_submitted_at=now - timedelta(minutes=40) if status == "COMPLETED" else None,
                                  sprechen_score=sprechen[0], sprechen_level="B1" if sprechen[0] else None, overall_level="B1" if result is not None else None)
        db.add(v)
        db.commit()
        return v.id

    def listing(self, db, who, key=None, **kw):
        from app.services.teacher import exams

        return exams.list_attempts(db, self.user(db, who), exam_key=key or f"level:{self.level_id}", **kw)

    # ---- the overview
    def test_overview_lists_every_exam_type_dynamically_and_never_shows_missing_as_zero(self):
        from app.services.teacher import exams

        with self.Session() as db:
            ov = exams.overview(db, self.user(db, "sa"))
            kinds = {t["kind"] for t in ov["exam_types"]}
            self.assertEqual(kinds, {"MULTILEVEL", "GOETHE_A1", "VIZU_LEVEL_CHECK"})  # what exists, nothing else
            ml = next(t for t in ov["exam_types"] if t["key"] == f"level:{self.level_id}")
            self.assertEqual((ml["attempts"], ml["students"], ml["awaiting"], ml["evaluated"], ml["in_progress"]), (0, 0, 0, 0, 0))
            self.assertEqual((ml["average_score"], ml["average_percentage"]), (None, None))  # nobody scored yet: not 0
            self.assertEqual([s["type"] for s in ml["sections"]], ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"])
            self.assertTrue(all(s["average"] is None and s["max"] == 75 for s in ml["sections"]))
            self.assertEqual(next(t for t in ov["exam_types"] if t["kind"] == "GOETHE_A1")["sections"][0]["max"], 12)
            self.assertEqual(ov["scope"], "ALL")

    def test_overview_counts_students_attempts_status_and_averages(self):
        from app.services.teacher import exams

        with self.Session() as db:
            self.make_attempt(db, "stA")  # waiting for Sprechen
            self.make_attempt(db, "stA", minutes_ago=30, sprechen="EMPTY")  # evaluated (Sprechen 0: nothing recorded)
            self.make_attempt(db, "stB", sprechen="MANUAL_TOTAL")  # evaluated
            self.make_attempt(db, "stN", status="IN_PROGRESS")
            self.make_attempt(db, "stAB", status="CANCELLED", sprechen="PENDING")  # never counted
            self.make_goethe_attempt(db, "stA")
            self.make_vizu(db, "stA", 1, result=80)
            self.make_vizu(db, "stB", 1, schreiben=(None, None))
            self.make_vizu(db, "stN", 1, status="IN_PROGRESS")
            ov = exams.overview(db, self.user(db, "sa"))
            ml = next(t for t in ov["exam_types"] if t["key"] == f"level:{self.level_id}")
            self.assertEqual((ml["attempts"], ml["students"], ml["in_progress"], ml["awaiting"], ml["evaluated"], ml["completed"]), (4, 3, 1, 1, 2, 3))
            by = {s["type"]: s for s in ml["sections"]}
            self.assertEqual((by["LESEN"]["started"], by["LESEN"]["evaluated"], by["LESEN"]["average"]), (4, 3, 60.0))
            self.assertEqual((by["SPRECHEN"]["awaiting"], by["SPRECHEN"]["evaluated"], by["SPRECHEN"]["in_progress"]), (1, 2, 1))
            self.assertEqual(by["SPRECHEN"]["average"], 20.0)  # (0 + 40) / 2 — the empty Sprechen is a real score of 0, a missing one is not counted
            self.assertEqual((ml["average_score"], ml["average_max"], ml["average_percentage"]), (185.0, 300.0, 61.7))  # (165 + 205) / 2 of 300 — graded attempts only
            goethe = next(t for t in ov["exam_types"] if t["kind"] == "GOETHE_A1")
            self.assertEqual((goethe["attempts"], goethe["evaluated"], goethe["average_score"], goethe["average_max"], goethe["average_percentage"]), (1, 1, 45.0, 60.0, 75.0))
            vizu = next(t for t in ov["exam_types"] if t["kind"] == "VIZU_LEVEL_CHECK")
            self.assertEqual((vizu["attempts"], vizu["students"], vizu["in_progress"], vizu["awaiting"], vizu["evaluated"]), (3, 3, 1, 1, 1))
            self.assertEqual((vizu["average_score"], vizu["average_max"]), (80.0, 100.0))
            self.assertEqual(ov["totals"]["awaiting"], ml["awaiting"] + goethe["awaiting"] + vizu["awaiting"])

    def test_a_teacher_sees_only_the_counts_of_their_students(self):
        from app.services.teacher import exams

        with self.Session() as db:
            self.make_attempt(db, "stA")
            self.make_attempt(db, "stB")
            self.make_attempt(db, "stB", minutes_ago=20)
            self.make_attempt(db, "stN")
            self.make_vizu(db, "stB", 1, result=70)
            key = f"level:{self.level_id}"
            a, b, c = (exams.overview(db, self.user(db, who)) for who in ("tcA", "tcB", "tcC"))
            pick = lambda ov, k: next(t for t in ov["exam_types"] if t["key"] == k)  # noqa: E731
            self.assertEqual((pick(a, key)["attempts"], pick(b, key)["attempts"], pick(c, key)["attempts"]), (1, 2, 0))
            self.assertEqual((pick(a, "vizu")["attempts"], pick(b, "vizu")["attempts"]), (0, 1))
            self.assertEqual((a["scope"], pick(c, key)["average_score"], pick(c, key)["students"]), ("TEACHER", None, 0))
            self.assertEqual(pick(exams.overview(db, self.user(db, "sa")), key)["attempts"], 4)

    # ---- the list
    def test_list_filters_search_sort_paging_and_tab_counts(self):
        with self.Session() as db:
            first = self.make_attempt(db, "stA", minutes_ago=300)
            second = self.make_attempt(db, "stA", minutes_ago=200, sprechen="LEGACY_AI")
            third = self.make_attempt(db, "stB", minutes_ago=100)
            fourth = self.make_attempt(db, "stN", minutes_ago=50, status="IN_PROGRESS")
            self.make_attempt(db, "stAB", status="CANCELLED")
            out = self.listing(db, "sa")
            self.assertEqual((out["total"], out["counts"]), (4, {"IN_PROGRESS": 1, "SUBMITTED": 0, "AWAITING_EVALUATION": 2, "EVALUATED": 1}))
            self.assertEqual([i["attempt_id"] for i in out["items"]], [fourth, third, second, first])  # newest first
            self.assertEqual([i["attempt_number"] for i in out["items"]], [1, 1, 2, 1])  # the second attempt of Sara
            self.assertEqual(self.listing(db, "sa", sort="oldest")["items"][0]["attempt_id"], first)
            self.assertEqual([i["student"]["name"] for i in self.listing(db, "sa", sort="name")["items"]], ["Nora Niemand", "Sara Schüler", "Sara Schüler", "Sami Zweiter"])
            row = next(i for i in out["items"] if i["attempt_id"] == third)
            self.assertEqual((row["status"], row["pending_sections"], row["total_score"], row["student"]["username"], row["exam_name"].startswith("TE Multilevel")),
                             ("AWAITING_EVALUATION", ["SPRECHEN"], None, f"te_stb_{self.tag}", True))  # no total yet: None, not 0
            self.assertEqual(row["sections"]["SPRECHEN"], {"status": "AWAITING_EVALUATION", "score": None, "max": 75, "source": None})
            self.assertIsNone(row["result_level"])  # waiting for a person: no level yet (the internal PENDING marker is never shown)
            self.assertEqual(row["sections"]["LESEN"]["status"], "EVALUATED")
            for status, wanted in (("IN_PROGRESS", [fourth]), ("AWAITING_EVALUATION", [third, first]), ("EVALUATED", [second])):
                got = self.listing(db, "sa", status=status)
                self.assertEqual(([i["attempt_id"] for i in got["items"]], got["total"]), (wanted, len(wanted)), status)
                self.assertEqual(got["counts"], out["counts"])  # the tab numbers do not depend on the selected tab
            self.assertEqual([i["attempt_id"] for i in self.listing(db, "sa", section="SPRECHEN", section_status="AWAITING_EVALUATION")["items"]], [third, first])
            self.assertEqual([i["attempt_id"] for i in self.listing(db, "sa", section="SPRECHEN", section_status="IN_PROGRESS")["items"]], [fourth])
            self.assertEqual([i["attempt_id"] for i in self.listing(db, "sa", section="SPRECHEN", section_status="NOT_STARTED")["items"]], [])
            self.assertEqual([i["attempt_id"] for i in self.listing(db, "sa", section="LESEN", section_status="EVALUATED")["items"]], [third, second, first])
            self.assertEqual(self.listing(db, "sa", search="sami")["total"], 1)
            self.assertEqual(self.listing(db, "sa", search="ZWEITER")["items"][0]["attempt_id"], third)
            self.assertEqual(self.listing(db, "sa", search=f"te-stb-{self.tag}")["total"], 1)  # e-mail
            self.assertEqual(self.listing(db, "sa", search=f"te_stn_{self.tag}")["total"], 1)  # user name
            self.assertEqual(self.listing(db, "sa", search=str(self.user_ids["stA"])[:8])["total"], 2)  # student id
            self.assertEqual(self.listing(db, "sa", search="sara schüler")["total"], 2)  # full name
            self.assertEqual(self.listing(db, "sa", search="%")["total"], 0)  # no wildcard
            self.assertEqual(self.listing(db, "sa", search="nobody")["total"], 0)
            self.assertEqual(self.listing(db, "sa", date_from=date.today() - timedelta(days=2), date_to=date.today() + timedelta(days=1))["total"], 4)
            self.assertEqual(self.listing(db, "sa", date_to=date.today() - timedelta(days=2))["total"], 0)  # nothing that old
            self.assertEqual(self.listing(db, "sa", date_from=date.today() + timedelta(days=1))["total"], 0)  # nothing in the future
            page = self.listing(db, "sa", page=2, page_size=3)
            self.assertEqual((len(page["items"]), page["total"], page["page"], page["page_size"]), (1, 4, 2, 3))
            self.assertEqual(self.listing(db, "sa", page=1, page_size=1000)["page_size"], 100)

    def test_list_rejects_bad_filters_and_unknown_exams(self):
        from fastapi import HTTPException

        with self.Session() as db:
            for kwargs, code, status in (({"status": "DONE"}, "STATUS_INVALID", 422), ({"section": "LESEN"}, "SECTION_FILTER_INVALID", 422),
                                         ({"section_status": "EVALUATED"}, "SECTION_FILTER_INVALID", 422),
                                         ({"section": "READING", "section_status": "EVALUATED"}, "SECTION_FILTER_INVALID", 422), ({"sort": "random"}, "SORT_INVALID", 422)):
                with self.subTest(kwargs=kwargs), self.assertRaises(HTTPException) as c:
                    self.listing(db, "sa", **kwargs)
                self.assertEqual((c.exception.status_code, c.exception.detail), (status, code))
            for key in ("level:" + str(uuid.uuid4()), "level:not-a-uuid", "other"):
                with self.subTest(key=key), self.assertRaises(HTTPException) as c:
                    self.listing(db, "sa", key=key)
                self.assertEqual(c.exception.status_code, 404)

    def test_the_list_of_a_teacher_is_limited_to_their_students(self):
        with self.Session() as db:
            a = self.make_attempt(db, "stA")
            b = self.make_attempt(db, "stB")
            ab = self.make_attempt(db, "stAB")
            n = self.make_attempt(db, "stN")
            ids = lambda who: {i["attempt_id"] for i in self.listing(db, who)["items"]}  # noqa: E731
            self.assertEqual((ids("tcA"), ids("tcB"), ids("tcC"), ids("sa")), ({a, ab}, {b, ab}, set(), {a, b, ab, n}))
            self.assertEqual(self.listing(db, "tcA", search="sami")["total"], 0)  # a search does not reach outside the scope either
            self.assertEqual(self.listing(db, "tcA")["counts"]["AWAITING_EVALUATION"], 2)

    # ---- the profile
    def test_profile_has_the_student_the_exam_and_all_four_sections_with_their_teile(self):
        from app.services.teacher import exams

        with self.Session() as db:
            self.make_attempt(db, "stA", minutes_ago=300)
            aid = self.make_attempt(db, "stA")
            d = exams.attempt_detail(db, self.user(db, "tcA"), aid)
            self.assertEqual((d["kind"], d["exam"]["level"], d["exam"]["provider"].startswith("TE Multilevel")), ("MULTILEVEL", "B1–C1", True))
            self.assertEqual((d["student"]["name"], d["student"]["id"], d["student"]["username"], d["student"]["email"]),
                             ("Sara Schüler", self.user_ids["stA"], f"te_sta_{self.tag}", f"te-sta-{self.tag}@test.local"))
            self.assertEqual([g["name"] for g in d["student"]["groups"]], [f"TE A {self.tag}"])
            at = d["attempt"]
            self.assertEqual((at["number"], at["test_title"], at["status"], at["attempt_status"], at["total_score"], at["max_score"], at["percentage"], at["result_level"]),
                             (2, "Modelltest TE", "AWAITING_EVALUATION", "SUBMITTED", None, 300, None, None))  # no total and no level yet: None, not 0 and not the internal PENDING marker
            self.assertIsNotNone(at["started_at"])
            self.assertEqual(d["evaluation"], {"status": "AWAITING_EVALUATION", "pending_sections": ["SPRECHEN"], "evaluators": []})
            self.assertEqual([s["type"] for s in d["sections"]], ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"])
            les, hoe, sch, spr = d["sections"]
            self.assertEqual((les["status"], les["score"], les["max"], les["percentage"], les["raw_points"], les["raw_max"], les["evaluated_by"]["kind"]),
                             ("EVALUATED", 60, 75, 80.0, 3, 4, "AUTO"))
            self.assertEqual([(t["title"], t["points"], t["max"], t["percentage"]) for t in les["teile"]], [("Teil 1", 1, 2, 50.0), ("Teil 2", 2, 2, 100.0)])
            q1, q2 = les["teile"][0]["questions"]
            self.assertEqual((q1["student_answer"], q1["correct_answer"], q1["is_correct"], q1["points"], q1["points_earned"]), (["b"], ["b"], True, 1, 1))
            self.assertEqual((q2["student_answer"], q2["correct_answer"], q2["is_correct"], q2["points_earned"]), (["a"], ["b"], False, 0))
            hq = hoe["teile"][0]["questions"]
            self.assertEqual((hoe["teile"][0]["points"], hoe["teile"][0]["max"], hq[1]["answered"], hq[1]["student_answer"], hq[1]["is_correct"], hq[1]["points_earned"]),
                             (1, 2, False, [], False, 0))  # unanswered: a real 0 of 1
            self.assertEqual((sch["status"], sch["score"], sch["source"], sch["evaluated_by"]["kind"]), ("EVALUATED", 50, "AI", "AI"))
            self.assertEqual([(t["key"], t["score"], t["max"], t["percentage"], t["answered"], t["answer"]) for t in sch["teile"]],
                             [("1.1", 4.0, 5.0, 80.0, True, "Ich habe keine Zeit."), ("1.2", 5.0, 7.0, 71.4, True, "Sehr geehrte Damen und Herren."), ("2", 15.0, 24.0, 62.5, False, "")])
            self.assertEqual((sch["teile"][0]["task"], sch["teile"][0]["explanation"], sch["teile"][0]["word_limit"]), ("Aufgabe Teil 1.1", "klar", 60))
            self.assertEqual((spr["status"], spr["score"], spr["percentage"], spr["level"], spr["evaluated_by"]), ("AWAITING_EVALUATION", None, None, None, None))
            self.assertEqual([(t["key"], t["max"], t["score"], t["percentage"], t["answered"]) for t in spr["teile"]],
                             [("1.1", 5.0, None, None, True), ("1.2", 5.0, None, None, True), ("2", 5.0, None, None, True), ("3", 6.0, None, None, False)])  # Teil 3 never recorded
            self.assertIsNone(spr["teile"][3]["recording"])
            self.assertTrue(spr["teile"][0]["recording"]["submission_id"] and spr["teile"][0]["transcript"].startswith("Ich heiße Ali"))
            self.assertEqual((spr["can_evaluate"], spr["evaluate_blocked"], spr["scheme"], spr["needs_teil_review"], spr["recordings"]), (True, None, None, False, 3))
            self.assertEqual(spr["history"], [])
            table = spr["conversion_table"]  # the official raw → 0–75 table the evaluation form previews with (raw 0, 0.5 … 21)
            self.assertEqual((len(table), table[0], table[36], table[42]), (43, 0, 64, 75))

    def test_profile_of_an_attempt_in_progress_and_of_a_goethe_attempt(self):
        from app.services.teacher import exams

        with self.Session() as db:
            running = self.make_attempt(db, "stA", status="IN_PROGRESS")
            d = exams.attempt_detail(db, self.user(db, "tcA"), running)
            self.assertEqual((d["attempt"]["status"], d["attempt"]["total_score"], d["attempt"]["submitted_at"]), ("IN_PROGRESS", None, None))
            self.assertEqual([s["status"] for s in d["sections"]], ["IN_PROGRESS" if s["type"] in ("SCHREIBEN", "SPRECHEN") else "SUBMITTED" for s in d["sections"]])
            self.assertTrue(all(s["score"] is None for s in d["sections"]))  # nothing is scored yet — not 0
            self.assertEqual(d["sections"][2]["status"], "IN_PROGRESS")
            gid = self.make_goethe_attempt(db, "stAB")
            g = exams.attempt_detail(db, self.user(db, "tcB"), gid)
            self.assertEqual((g["kind"], g["attempt"]["total_score"], g["attempt"]["max_score"], g["attempt"]["status"], g["attempt"]["result_level"]), ("GOETHE_A1", 45, 60, "EVALUATED", "GUT"))
            self.assertEqual([(s["score"], s["max"]) for s in g["sections"]], [(9, 12), (8, 12), (10, 12), (7, 12)])
            self.assertEqual(g["sections"][3]["can_evaluate"], False)
            self.assertEqual(g["sections"][3]["evaluate_blocked"], "GOETHE_A1")  # Goethe A1 keeps its own scoring
            self.assertIsNone(g["sections"][3]["conversion_table"])

    def test_a_teacher_never_opens_or_evaluates_an_attempt_outside_their_scope(self):
        from fastapi import HTTPException

        from app.services.teacher import exams

        with self.Session() as db:
            from sqlalchemy import select

            from app.models.mock_attempt_section import MockAttemptSection
            from app.models.mock_speaking_submission import MockSpeakingSubmission

            aid = self.make_attempt(db, "stB")
            sub = db.scalar(select(MockSpeakingSubmission.id).where(MockSpeakingSubmission.attempt_id == aid).limit(1))
            for call in (lambda: exams.attempt_detail(db, self.user(db, "tcA"), aid),
                         lambda: exams.evaluate_speaking(db, self.user(db, "tcA"), aid, MID, None, None, None),
                         lambda: exams.recording(db, self.user(db, "tcA"), sub),
                         lambda: exams.attempt_detail(db, self.user(db, "tcC"), aid),
                         lambda: exams.attempt_detail(db, self.user(db, "tcA"), uuid.uuid4())):
                with self.assertRaises(HTTPException) as c:
                    call()
                self.assertEqual(c.exception.status_code, 404)
            self.assertEqual((exams.attempt_detail(db, self.user(db, "tcB"), aid)["attempt"]["id"], exams.attempt_detail(db, self.user(db, "sa"), aid)["attempt"]["id"]), (aid, aid))
            self.assertEqual(exams.recording(db, self.user(db, "tcB"), sub)[1], "audio/webm")
            self.assertEqual(exams.recording(db, self.user(db, "sa"), sub)[0].name, "a.webm")
            from app.services.mock_exam import multilevel_speaking_eval as speaking_eval

            section_id = db.scalar(select(MockAttemptSection.id).where(MockAttemptSection.attempt_id == aid, MockAttemptSection.section_type == "SPRECHEN"))
            self.assertFalse(speaking_eval.has_evaluation(db, section_id))
            cancelled = self.make_attempt(db, "stA", status="CANCELLED")
            with self.assertRaises(HTTPException) as c:
                exams.attempt_detail(db, self.user(db, "sa"), cancelled)  # a cancelled attempt is not shown to anybody
            self.assertEqual(c.exception.status_code, 404)

    # ---- evaluating Sprechen from the panel
    def test_evaluation_from_the_panel_moves_the_attempt_to_evaluated_and_shows_everything(self):
        from fastapi import HTTPException

        from app.services.teacher import exams

        with self.Session() as db:
            aid = self.make_attempt(db, "stAB")
            out = exams.evaluate_speaking(db, self.user(db, "tcA"), aid, MID, "Gut gemacht", {"1.1": "kurz", "3": "stark"}, "203.0.113.9")
            self.assertEqual((out["result"]["raw"], out["result"]["converted"], out["result"]["attempt_status"]), (18.0, 64, "GRADED"))
            d = out["attempt"]
            self.assertEqual((d["attempt"]["status"], d["attempt"]["total_score"], d["attempt"]["percentage"], d["evaluation"]["pending_sections"], d["evaluation"]["evaluators"]),
                             ("EVALUATED", 60 + 55 + 50 + 64, round((60 + 55 + 50 + 64) * 100 / 300, 1), [], ["Anna Lehrer"]))
            spr = d["sections"][3]
            self.assertEqual((spr["status"], spr["score"], spr["source"], spr["scheme"], spr["feedback"], spr["evaluated_by"]["kind"], spr["evaluated_by"]["name"]),
                             ("EVALUATED", 64, "MANUAL", "TEIL_V2", "Gut gemacht", "PERSON", "Anna Lehrer"))
            self.assertEqual([(t["key"], t["score"], t["max"], t["percentage"], t["feedback"]) for t in spr["teile"]],
                             [("1.1", 4.0, 5.0, 80.0, "kurz"), ("1.2", 3.5, 5.0, 70.0, None), ("2", 5.0, 5.0, 100.0, None), ("3", 5.5, 6.0, 91.7, "stark")])
            self.assertTrue(all(t["evaluated_by"]["kind"] == "PERSON" and t["evaluated_by"]["name"] == "Anna Lehrer" for t in spr["teile"]))
            self.assertEqual((spr["evaluation"]["raw"], spr["evaluation"]["raw_max"], spr["evaluation"]["converted"]), (18.0, 21.0, 64))
            self.assertEqual((spr["needs_teil_review"], spr["can_evaluate"], len(spr["history"])), (False, True, 1))
            # the list: moved from "awaiting" to "evaluated", the evaluator is named
            row = next(i for i in self.listing(db, "tcA", status="EVALUATED")["items"] if i["attempt_id"] == aid)
            self.assertEqual((row["total_score"], row["evaluators"], row["pending_sections"]), (229, ["Anna Lehrer"], []))
            self.assertEqual(self.listing(db, "tcA", status="AWAITING_EVALUATION")["total"], 0)
            # a colleague who also teaches this student cannot replace it, the Super Admin can; the profile says so
            blocked = exams.attempt_detail(db, self.user(db, "tcB"), aid)["sections"][3]
            self.assertEqual((blocked["can_evaluate"], blocked["evaluate_blocked"]), (False, "OTHER_EVALUATOR"))
            with self.assertRaises(HTTPException) as c:
                exams.evaluate_speaking(db, self.user(db, "tcB"), aid, {"1.1": 1, "1.2": 1, "2": 1, "3": 1}, None, None, None)
            self.assertEqual((c.exception.status_code, c.exception.detail), (409, "ALREADY_EVALUATED_BY_OTHER"))
            db.rollback()
            self.assertEqual(exams.attempt_detail(db, self.user(db, "tcA"), aid)["sections"][3]["score"], 64)
            again = exams.evaluate_speaking(db, self.user(db, "sa"), aid, {"1.1": 5, "1.2": 5, "2": 5, "3": 6}, None, None, None)
            self.assertEqual((again["result"]["converted"], again["attempt"]["sections"][3]["evaluated_by"]["name"]), (75, "Ada Admin"))
            self.assertEqual(again["attempt"]["sections"][3]["can_evaluate"], True)  # the Super Admin always may
            self.assertEqual(len(again["attempt"]["sections"][3]["history"]), 2)

    def test_invalid_points_from_the_panel_are_refused(self):
        from fastapi import HTTPException

        from app.services.teacher import exams

        with self.Session() as db:
            aid = self.make_attempt(db, "stA")
            for points, code in (({**MID, "1.1": 5.5}, "TEIL_ABOVE_MAX:1.1"), ({**MID, "3": 6.5}, "TEIL_ABOVE_MAX:3"), ({"1.1": 1}, "TEIL_MISSING:1.2")):
                with self.subTest(code=code), self.assertRaises(HTTPException) as c:
                    exams.evaluate_speaking(db, self.user(db, "tcA"), aid, points, None, None, None)
                self.assertEqual(c.exception.status_code, 422)
                self.assertTrue(c.exception.detail.startswith(code))
            d = exams.attempt_detail(db, self.user(db, "tcA"), aid)
            self.assertEqual((d["sections"][3]["score"], d["attempt"]["status"]), (None, "AWAITING_EVALUATION"))  # nothing was stored

    # ---- historical results
    def test_historical_sprechen_results_are_shown_as_they_were_and_marked_for_review(self):
        from app.services.teacher import exams

        with self.Session() as db:
            legacy = self.make_attempt(db, "stA", sprechen="LEGACY_AI", minutes_ago=300)
            manual = self.make_attempt(db, "stA", sprechen="MANUAL_TOTAL", minutes_ago=200)
            empty = self.make_attempt(db, "stA", sprechen="EMPTY", minutes_ago=100, recordings=())
            viewer = self.user(db, "tcA")
            d = exams.attempt_detail(db, viewer, legacy)["sections"][3]
            self.assertEqual((d["score"], d["status"], d["source"], d["scheme"], d["needs_teil_review"]), (45, "EVALUATED", "AI", None, True))
            self.assertTrue(all(t["score"] is None and t["percentage"] is None for t in d["teile"]))  # the four Teile are NOT invented from the old three tasks
            self.assertEqual([(t["teil"], t["score"], t["max"]) for t in d["legacy_teile"]], [("1", 6.5, 7.0), ("2", 5.0, 7.0), ("3", 0.0, 7.0)])  # as it was
            self.assertEqual(d["evaluation"]["raw"], 11.5)
            m = exams.attempt_detail(db, viewer, manual)["sections"][3]
            self.assertEqual((m["score"], m["source"], m["scheme"], m["needs_teil_review"], m["legacy_teile"], m["evaluated_by"]["name"]), (40, "MANUAL", None, True, None, "Ada Admin"))
            e = exams.attempt_detail(db, viewer, empty)["sections"][3]
            self.assertEqual((e["score"], e["source"], e["needs_teil_review"], e["recordings"]), (0, "AUTO", False, 0))  # nothing was recorded: nothing to review
            for aid in (legacy, manual, empty):
                self.assertEqual(exams.attempt_detail(db, viewer, aid)["attempt"]["status"], "EVALUATED")
            # a teacher may evaluate the historical one by the new scheme: it replaces nothing silently — the AI result stays as history
            self.assertEqual(exams.attempt_detail(db, viewer, legacy)["sections"][3]["can_evaluate"], True)
            self.assertEqual(exams.attempt_detail(db, viewer, manual)["sections"][3]["evaluate_blocked"], "OTHER_EVALUATOR")  # the Super Admin's score is not a teacher's to replace

    # ---- the VIZU level check
    def test_the_vizu_level_check_is_listed_with_its_own_statuses_and_scale(self):
        from app.services.teacher import exams

        with self.Session() as db:
            done = self.make_vizu(db, "stA", 1, result=80, sprechen=(70, None))
            waiting = self.make_vizu(db, "stA", 2, schreiben=(None, None))
            running = self.make_vizu(db, "stB", 1, status="IN_PROGRESS")
            out = exams.list_attempts(db, self.user(db, "sa"), exam_key="vizu")
            self.assertEqual((out["total"], out["counts"]), (3, {"IN_PROGRESS": 1, "SUBMITTED": 0, "AWAITING_EVALUATION": 1, "EVALUATED": 1}))
            by = {i["attempt_id"]: i for i in out["items"]}
            self.assertEqual((by[done]["status"], by[done]["total_score"], by[done]["max_score"], by[done]["attempt_number"]), ("EVALUATED", 80, 100, 1))
            self.assertEqual((by[waiting]["status"], by[waiting]["total_score"], by[waiting]["max_score"], by[waiting]["pending_sections"]),
                             ("AWAITING_EVALUATION", None, None, ["SCHREIBEN", "SPRECHEN"]))
            self.assertEqual(by[running]["status"], "IN_PROGRESS")
            self.assertEqual(by[done]["sections"]["HOEREN"], {"status": "EVALUATED", "score": 60.5, "max": 100, "source": None})
            self.assertEqual(exams.list_attempts(db, self.user(db, "tcA"), exam_key="vizu")["total"], 2)  # only Sara's two
            self.assertEqual(exams.list_attempts(db, self.user(db, "sa"), exam_key="vizu", section="SCHREIBEN", section_status="AWAITING_EVALUATION")["total"], 1)
            self.assertEqual(exams.list_attempts(db, self.user(db, "sa"), exam_key="vizu", status="EVALUATED")["items"][0]["attempt_id"], done)
            d = exams.attempt_detail(db, self.user(db, "tcA"), done)
            self.assertEqual((d["kind"], d["attempt"]["total_score"], d["attempt"]["max_score"], d["attempt"]["number"], d["student"]["name"]), ("VIZU_LEVEL_CHECK", 80, 100, 1, "Sara Schüler"))
            self.assertEqual([(s["type"], s["status"], s["score"], s["max"]) for s in d["sections"]],
                             [("LESEN", "EVALUATED", 70, 100), ("HOEREN", "EVALUATED", 60.5, 100), ("SCHREIBEN", "EVALUATED", 90, 100), ("SPRECHEN", "EVALUATED", 70, 100)])
            self.assertEqual(d["sections"][2]["details"]["review_path"], "/teacher/schreiben")
            w = exams.attempt_detail(db, self.user(db, "tcA"), waiting)
            self.assertEqual((w["sections"][2]["status"], w["sections"][2]["score"], w["attempt"]["total_score"]), ("AWAITING_EVALUATION", None, None))
            from fastapi import HTTPException

            with self.assertRaises(HTTPException) as c:
                exams.attempt_detail(db, self.user(db, "tcA"), running)  # Sami is not in Anna's groups
            self.assertEqual(c.exception.status_code, 404)

    # ---- the routes with the real dependencies
    def test_routes_serve_the_scoped_data(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        with self.Session() as db:
            a = self.make_attempt(db, "stA")
            b = self.make_attempt(db, "stB")
            ids = {w: SimpleNamespace(id=self.user_ids[w], role=self.user(db, w).role, must_change_password=False) for w in ("tcA", "sa")}
        client = TestClient(app)
        try:
            app.dependency_overrides[get_current_user] = lambda: ids["tcA"]
            r = client.get(f"/api/v1/teacher/exams/attempts?exam=level:{self.level_id}")
            self.assertEqual((r.status_code, [i["attempt_id"] for i in r.json()["items"]], r.headers["cache-control"]), (200, [str(a)], "private, no-store"))
            self.assertEqual(client.get(f"/api/v1/teacher/exams/attempts/{b}").status_code, 404)
            self.assertEqual(client.get(f"/api/v1/teacher/exams/attempts/{a}").json()["attempt"]["id"], str(a))
            self.assertEqual(client.get("/api/v1/teacher/exams/attempts?exam=level:x").status_code, 404)
            self.assertEqual(client.get(f"/api/v1/teacher/exams/attempts?exam=level:{self.level_id}&status=WRONG").status_code, 422)
            self.assertEqual(client.get(f"/api/v1/teacher/exams/attempts?exam=level:{self.level_id}&page_size=1000").status_code, 422)
            self.assertEqual(client.get("/api/v1/teacher/exams/overview").status_code, 200)
            bad = client.post(f"/api/v1/teacher/exams/attempts/{a}/speaking-evaluation", json={"points": {**MID, "1.1": 9}})
            self.assertEqual((bad.status_code, bad.json()["message"].startswith("TEIL_ABOVE_MAX:1.1")), (422, True))
            self.assertEqual(client.post(f"/api/v1/teacher/exams/attempts/{a}/speaking-evaluation", json={"points": MID, "role": "x"}).status_code, 422)  # no extra fields
            self.assertEqual(client.post(f"/api/v1/teacher/exams/attempts/{b}/speaking-evaluation", json={"points": MID}).status_code, 404)
            ok = client.post(f"/api/v1/teacher/exams/attempts/{a}/speaking-evaluation", json={"points": MID, "feedback": "Gut"})
            self.assertEqual((ok.status_code, ok.json()["result"]["converted"], ok.json()["attempt"]["sections"][3]["score"]), (200, 64, 64))
            sub = ok.json()["attempt"]["sections"][3]["teile"][0]["recording"]["submission_id"]
            audio = client.get(f"/api/v1/teacher/exams/recordings/{sub}")
            self.assertEqual((audio.status_code, audio.headers["content-type"], audio.headers["cache-control"]), (200, "audio/webm", "private, no-store"))
            app.dependency_overrides[get_current_user] = lambda: ids["sa"]
            self.assertEqual(client.get(f"/api/v1/teacher/exams/attempts/{b}").status_code, 200)
            self.assertEqual(client.get("/teacher/exams/overview").status_code, 200)  # the bare mount too
        finally:
            app.dependency_overrides.pop(get_current_user, None)


if __name__ == "__main__":
    unittest.main()
