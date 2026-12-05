"""Sprechen scored Teil by Teil by a teacher / Super Admin (owner 2026-12-05): Teil 1.1 0–5, Teil 1.2 0–5, Teil 2 0–5, Teil 3 0–6 → raw 0–21 →
the SAME official Speaking table as before → 0–75 (multilevel_scoring.validate_teil_points, multilevel_speaking_eval, the views of
multilevel_exam_service / study_groups.multilevel). Pure: every range, step, missing / unknown Teil, the sum and the conversion (the table,
not a proportional formula). Against PostgreSQL (VIZU_WB_TEST_DB_URL): the four rows + section score + attempt total + history + audit,
validation leaves nothing behind, role / ownership rules, an AI result never replaces the evaluation, student / staff views, a Super Admin's
free score on top, historical results are not zero-filled, the table constraints."""

import math
import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.services.mock_exam import multilevel_scoring as scoring

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")

FULL = {"1.1": 5, "1.2": 5, "2": 5, "3": 6}
MID = {"1.1": 4, "1.2": 3.5, "2": 5, "3": 5.5}  # raw 18.0 → 64 in the official table (B2 band)


class TestTeilScoring(unittest.TestCase):
    def test_the_maxima_are_5_5_5_6_and_add_up_to_21(self):
        self.assertEqual(scoring.SPRECHEN_TEILE, (("1.1", 5.0), ("1.2", 5.0), ("2", 5.0), ("3", 6.0)))
        self.assertEqual(sum(scoring.SPRECHEN_TEIL_MAX.values()), scoring.SPRECHEN_RAW_MAX)
        self.assertEqual(scoring.SPRECHEN_RAW_MAX, 21.0)

    def test_teil_keys_of_the_titles(self):
        self.assertEqual([scoring.sprechen_teil_key(t) for t in ("Teil 1.1", "Teil 1.2", "teil 2", "Teil 3", "Teil 1 . 2")], ["1.1", "1.2", "2", "3", "1.2"])
        self.assertEqual([scoring.sprechen_teil_key(t) for t in ("Teil 1", "Teil 4", "Teil 1.3", "Aufgabe", "", None)], [None] * 6)

    def test_valid_points_and_their_sum(self):
        self.assertEqual(scoring.validate_teil_points(FULL), ({"1.1": 5.0, "1.2": 5.0, "2": 5.0, "3": 6.0}, 21.0))
        self.assertEqual(scoring.validate_teil_points({"1.1": 0, "1.2": 0, "2": 0, "3": 0}), ({"1.1": 0.0, "1.2": 0.0, "2": 0.0, "3": 0.0}, 0.0))
        self.assertEqual(scoring.validate_teil_points(MID)[1], 18.0)
        self.assertEqual(scoring.validate_teil_points({"1.1": 0.5, "1.2": 1.5, "2": 2.5, "3": 3.5})[1], 8.0)

    def test_each_teil_has_its_own_range(self):
        for key, maximum in scoring.SPRECHEN_TEILE:
            ok = {**FULL, key: maximum}
            self.assertEqual(scoring.validate_teil_points(ok)[0][key], maximum)
            for bad, code in ((maximum + 0.5, "TEIL_ABOVE_MAX"), (maximum + 1, "TEIL_ABOVE_MAX"), (-0.5, "TEIL_NEGATIVE"), (-1, "TEIL_NEGATIVE")):
                with self.subTest(teil=key, value=bad), self.assertRaises(ValueError) as c:
                    scoring.validate_teil_points({**FULL, key: bad})
                self.assertEqual(str(c.exception), f"{code}:{key}")

    def test_six_is_only_allowed_in_teil_3(self):
        self.assertEqual(scoring.validate_teil_points({**FULL, "3": 6})[1], 21.0)
        for key in ("1.1", "1.2", "2"):
            with self.subTest(teil=key), self.assertRaises(ValueError):
                scoring.validate_teil_points({**FULL, key: 6})

    def test_nothing_is_rounded_or_guessed(self):
        for bad, code in (({**FULL, "1.1": 4.3}, "TEIL_STEP:1.1"), ({**FULL, "2": 2.25}, "TEIL_STEP:2"), ({**FULL, "3": 5.75}, "TEIL_STEP:3"),
                          ({**FULL, "1.1": "4"}, "TEIL_INVALID:1.1"), ({**FULL, "1.2": True}, "TEIL_INVALID:1.2"), ({**FULL, "2": math.nan}, "TEIL_INVALID:2"),
                          ({**FULL, "3": math.inf}, "TEIL_INVALID:3"), ({**FULL, "1.1": [4]}, "TEIL_INVALID:1.1"),
                          ({"1.1": 5, "1.2": 5, "2": 5}, "TEIL_MISSING:3"), ({**FULL, "1.1": None}, "TEIL_MISSING:1.1"),
                          ({**FULL, "4": 3}, "TEIL_UNKNOWN:4"), ({**FULL, "1": 3}, "TEIL_UNKNOWN:1"), ([5, 5, 5, 6], "TEIL_INVALID:points"),
                          (None, "TEIL_INVALID:points")):
            with self.subTest(bad=str(bad)), self.assertRaises(ValueError) as c:
                scoring.validate_teil_points(bad)
            self.assertEqual(str(c.exception), code)

    def test_the_conversion_is_the_official_table_not_a_proportional_formula(self):
        raw = scoring.validate_teil_points(MID)[1]
        self.assertEqual((raw, scoring.speaking_raw_to_rating(raw)), (18.0, 64))
        self.assertEqual(scoring.speaking_raw_to_rating(21), 75)
        self.assertEqual(scoring.speaking_raw_to_rating(0), 0)
        self.assertEqual(scoring.speaking_raw_to_rating(10.5), 42)  # 10.5 / 21 × 75 would be 37.5 — the table is what counts
        self.assertEqual(scoring.speaking_raw_to_rating(12), 46)  # 12 / 21 × 75 = 42.9
        self.assertEqual(scoring.get_scoring_scale_version(), scoring.OFFICIAL_SCALE)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestTeilEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, select
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.models.certification_provider import CertificationProvider
        from app.models.kompetenz import Kompetenz
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.user import User
        from app.services.mock_exam import multilevel_service

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        if db.scalar(select(MockExamLevel).where(MockExamLevel.title == multilevel_service.LEVEL_TITLE)):
            db.close()
            raise unittest.SkipTest("the test database already holds a Multilevel level")
        tag = uuid.uuid4().hex[:6]
        users = {}
        for name, role, first, last in (("st", "STUDENT", "Sara", "Schüler"), ("st2", "STUDENT", "Sami", "Zweiter"), ("tc", "TEACHER", "Anna", "Lehrer"),
                                         ("tc2", "TEACHER", "Bert", "Kollege"), ("sa", "SUPER_ADMIN", "Ada", "Admin")):
            users[name] = User(email=f"mse-{name}-{tag}@test.local", username=f"mse_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                               is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz", first_name=first, last_name=last)
            db.add(users[name])
        db.flush()
        provider = CertificationProvider(name=f"MSE {tag}", code=f"MSE{tag}", is_active=True)
        db.add(provider)
        db.flush()
        level = MockExamLevel(provider_id=provider.id, level="B1–C1", title=multilevel_service.LEVEL_TITLE, is_active=True)
        db.add(level)
        db.flush()
        test = ModelTest(level_id=level.id, title="Modelltest Teile", status="PUBLISHED", sort_order=1)
        db.add(test)
        db.flush()
        cls.kompetenz = {}
        for i, kind in enumerate(["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"], start=1):
            k = Kompetenz(model_test_id=test.id, type=kind, title=kind.title(), total_points=0, duration_minutes=10, sort_order=i)
            db.add(k)
            db.flush()
            cls.kompetenz[kind] = k.id
        db.commit()
        cls.test_id, cls.level_id, cls.provider_id = test.id, level.id, provider.id
        cls.user_ids = {k: u.id for k, u in users.items()}
        db.close()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.lesson_skill import AiEvaluation
        from app.models.study_group import StudyGroup
        from app.models.user import User

        ids = list(cls.user_ids.values())
        with cls.Session() as db:
            db.execute(delete(StudyGroup).where(StudyGroup.teacher_id.in_(ids)))
            db.execute(delete(AiEvaluation).where(AiEvaluation.kind == "ML_SECTION", AiEvaluation.user_id.in_(ids)))
            db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in ids])))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_([str(i) for i in ids])))
            db.execute(delete(User).where(User.id.in_(ids)))
            db.commit()
        cls.engine.dispose()

    # ---- helpers
    def user(self, db, name):
        from app.models.user import User

        return db.get(User, self.user_ids[name])

    def make_attempt(self, db, who="st", sprechen="SUBMITTED", attempt_status="SUBMITTED", sprechen_score=None):
        """A finished attempt of `who`: Lesen 60 / Hören 55 / Schreiben 50 scored, Sprechen closed and waiting (the AI worker does not run here)."""
        from app.models.mock_attempt_section import MockAttemptSection
        from app.models.mock_test_attempt import MockTestAttempt

        now = datetime.now(timezone.utc)
        a = MockTestAttempt(model_test_id=self.test_id, user_id=self.user_ids[who], status=attempt_status, started_at=now - timedelta(hours=2),
                            submitted_at=now - timedelta(hours=1), time_spent_seconds=3000, max_score=300)
        db.add(a)
        db.flush()
        for kind, score in (("LESEN", 60), ("HOEREN", 55), ("SCHREIBEN", 50), ("SPRECHEN", sprechen_score)):
            open_ = kind == "SPRECHEN" and sprechen == "OPEN"
            db.add(MockAttemptSection(attempt_id=a.id, kompetenz_id=self.kompetenz[kind], section_type=kind, status="OPEN" if open_ else "SUBMITTED",
                                      started_at=now - timedelta(hours=2), deadline_at=now + timedelta(hours=1) if open_ else now - timedelta(hours=1),
                                      submitted_at=None if open_ else now - timedelta(hours=1), duration_seconds=900,
                                      raw_points=20 if kind in ("LESEN", "HOEREN") else None, raw_max=35 if kind in ("LESEN", "HOEREN") else None,
                                      score=score, auto_score=score, score_source={"LESEN": "AUTO", "HOEREN": "AUTO", "SCHREIBEN": "AI"}.get(kind),
                                      ai_status=None if kind in ("LESEN", "HOEREN") else "DONE" if score is not None else "PENDING"))
        db.commit()
        return a.id

    def section(self, db, attempt_id, kind="SPRECHEN"):
        from app.models.mock_attempt_section import MockAttemptSection

        db.expire_all()
        return db.query(MockAttemptSection).filter_by(attempt_id=attempt_id, section_type=kind).one()

    def rows(self, db, attempt_id):
        from app.models.mock_speaking_teil_score import MockSpeakingTeilScore

        s = self.section(db, attempt_id)
        return {r.teil_key: r for r in db.query(MockSpeakingTeilScore).filter_by(section_id=s.id)}

    def history(self, db, attempt_id):
        from app.services.mock_exam import multilevel_exam_service as exam

        return exam._history(db, self.section(db, attempt_id).id)

    def evaluate(self, db, who, attempt_id, points=None, **kwargs):
        from app.services.mock_exam import multilevel_speaking_eval as speaking_eval

        return speaking_eval.evaluate(db, self.user(db, who), attempt_id, MID if points is None else points, **kwargs)

    # ---- the evaluation itself
    def test_teacher_evaluation_stores_four_teile_converts_and_grades_the_attempt(self):
        from app.models.audit_log import AuditLog
        from app.models.mock_test_attempt import MockTestAttempt

        with self.Session() as db:
            aid = self.make_attempt(db)
            out = self.evaluate(db, "tc", aid, feedback="  Gut gesprochen.  ", teil_feedback={"1.1": "Etwas kurz", "3": "Sehr gut", "2": ""}, ip="203.0.113.5")
            self.assertEqual((out["raw"], out["raw_max"], out["converted"], out["score"]), (18.0, 21.0, 64, 64))
            self.assertEqual(out["teile"], {"1.1": 4.0, "1.2": 3.5, "2": 5.0, "3": 5.5})
            s = self.section(db, aid)
            self.assertEqual((s.score, s.override_score, s.score_source, s.level, s.graded_by, s.feedback),
                             (64, 64, "MANUAL", "B2", self.user_ids["tc"], "Gut gesprochen."))
            self.assertIsNotNone(s.graded_at)
            self.assertEqual(s.auto_score, None)  # nothing of the AI is touched
            rows = self.rows(db, aid)
            self.assertEqual({k: (r.points, r.max_points) for k, r in rows.items()}, {"1.1": (4.0, 5.0), "1.2": (3.5, 5.0), "2": (5.0, 5.0), "3": (5.5, 6.0)})
            self.assertEqual({k: r.feedback for k, r in rows.items()}, {"1.1": "Etwas kurz", "1.2": None, "2": None, "3": "Sehr gut"})
            self.assertTrue(all(r.evaluator_id == self.user_ids["tc"] and r.evaluator_role == "TEACHER" and r.evaluated_at for r in rows.values()))
            attempt = db.get(MockTestAttempt, aid)
            self.assertEqual((attempt.status, attempt.total_score), ("GRADED", 60 + 55 + 50 + 64))
            hist = self.history(db, aid)
            self.assertEqual([(h["source"], h["status"], h["old_score"], h["new_score"], h["raw"], h["raw_max"], h["scale_version"], h["actor"]) for h in hist],
                             [("MANUAL_OVERRIDE", "SUCCEEDED", None, 64, 18.0, 21.0, scoring.OFFICIAL_SCALE, self.user(db, "tc").username)])
            audit = db.query(AuditLog).filter_by(action="multilevel_speaking_teil_evaluation", actor_id=str(self.user_ids["tc"])).order_by(AuditLog.created_at.desc()).first()
            self.assertIn("teile=4/3.5/5/5.5", audit.details)
            self.assertIn("raw=18/21", audit.details)

    def test_every_invalid_input_is_refused_and_leaves_nothing_behind(self):
        from fastapi import HTTPException

        with self.Session() as db:
            aid = self.make_attempt(db)
            cases = (({**MID, "1.1": 5.5}, "TEIL_ABOVE_MAX:1.1"), ({**MID, "1.2": 6}, "TEIL_ABOVE_MAX:1.2"), ({**MID, "2": 5.5}, "TEIL_ABOVE_MAX:2"),
                     ({**MID, "3": 6.5}, "TEIL_ABOVE_MAX:3"), ({**MID, "3": -0.5}, "TEIL_NEGATIVE:3"), ({**MID, "2": 3.3}, "TEIL_STEP:2"),
                     ({"1.1": 4, "1.2": 3, "2": 2}, "TEIL_MISSING:3"), ({**MID, "5": 1}, "TEIL_UNKNOWN:5"), ({**MID, "1.1": "4"}, "TEIL_INVALID:1.1"))
            for points, code in cases:
                with self.subTest(code=code), self.assertRaises(HTTPException) as c:
                    self.evaluate(db, "tc", aid, points)
                self.assertEqual(c.exception.status_code, 422)
                self.assertTrue(c.exception.detail.startswith(code), c.exception.detail)
            for kwargs, code in (({"feedback": "x" * 4001}, "FEEDBACK_TOO_LONG"), ({"feedback": 5}, "FEEDBACK_INVALID"), ({"teil_feedback": {"4": "x"}}, "TEIL_UNKNOWN:4"),
                                 ({"teil_feedback": ["x"]}, "TEIL_FEEDBACK_INVALID"), ({"teil_feedback": {"1.1": "x" * 1501}}, "TEIL_FEEDBACK_TOO_LONG")):
                with self.subTest(code=code), self.assertRaises(HTTPException) as c:
                    self.evaluate(db, "tc", aid, **kwargs)
                self.assertTrue(c.exception.detail.startswith(code), c.exception.detail)
            self.assertIn("allows 0–5", self.evaluate_error(db, aid, {**MID, "1.1": 5.5}))
            self.assertIn("allows 0–6", self.evaluate_error(db, aid, {**MID, "3": 7}))
            s = self.section(db, aid)
            self.assertEqual((s.score, s.override_score, s.score_source, s.graded_by, s.feedback), (None, None, None, None, None))
            self.assertEqual(self.rows(db, aid), {})
            self.assertEqual(self.history(db, aid), [])

    def evaluate_error(self, db, aid, points):
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as c:
            self.evaluate(db, "tc", aid, points)
        return c.exception.detail

    def test_the_maximum_is_21_and_converts_to_75(self):
        with self.Session() as db:
            aid = self.make_attempt(db)
            out = self.evaluate(db, "sa", aid, FULL)
            self.assertEqual((out["raw"], out["converted"], out["attempt_status"], out["total_score"]), (21.0, 75, "GRADED", 60 + 55 + 50 + 75))
            self.assertEqual(self.section(db, aid).level, "C1")
            zero = self.make_attempt(db, "st2")
            out = self.evaluate(db, "tc", zero, {"1.1": 0, "1.2": 0, "2": 0, "3": 0})
            self.assertEqual((out["raw"], out["converted"], out["score"]), (0.0, 0, 0))  # a person's 0 is a score, not "missing"
            self.assertEqual(self.section(db, zero).score, 0)

    def test_re_evaluation_updates_the_same_four_rows_and_keeps_the_history(self):
        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid, MID, feedback="Erste Bewertung")
            before = {k: r.id for k, r in self.rows(db, aid).items()}
            out = self.evaluate(db, "tc", aid, {"1.1": 5, "1.2": 5, "2": 4, "3": 6})
            self.assertEqual((out["raw"], out["converted"]), (20.0, 71))
            rows = self.rows(db, aid)
            self.assertEqual({k: r.id for k, r in rows.items()}, before)  # updated in place, still one row per Teil
            self.assertEqual({k: r.points for k, r in rows.items()}, {"1.1": 5.0, "1.2": 5.0, "2": 4.0, "3": 6.0})
            self.assertEqual(self.section(db, aid).feedback, "Erste Bewertung")  # no new comment given: the old one stays
            hist = self.history(db, aid)
            self.assertEqual([(h["old_score"], h["new_score"]) for h in hist], [(64, 71), (None, 64)])
            self.assertEqual(self.history(db, aid)[0]["raw"], 20.0)

    # ---- who may evaluate
    def test_only_teachers_and_super_admins_evaluate(self):
        from fastapi import HTTPException

        with self.Session() as db:
            aid = self.make_attempt(db)
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "st", aid)  # the student himself
            self.assertEqual((c.exception.status_code, c.exception.detail), (403, "EVALUATOR_ROLE_REQUIRED"))
            self.assertEqual((self.section(db, aid).score, self.rows(db, aid)), (None, {}))

    def test_a_teacher_never_replaces_a_colleagues_or_the_admins_evaluation_silently(self):
        from fastapi import HTTPException

        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid, MID)
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc2", aid, FULL)
            self.assertEqual((c.exception.status_code, c.exception.detail), (409, "ALREADY_EVALUATED_BY_OTHER"))
            db.rollback()
            self.assertEqual(self.section(db, aid).score, 64)
            self.assertEqual({k: r.points for k, r in self.rows(db, aid).items()}, {"1.1": 4.0, "1.2": 3.5, "2": 5.0, "3": 5.5})
            self.evaluate(db, "tc", aid, {"1.1": 3, "1.2": 3, "2": 3, "3": 3})  # the evaluator may correct their own
            self.evaluate(db, "sa", aid, FULL)  # the Super Admin may always
            self.assertEqual({k: (r.evaluator_id, r.evaluator_role) for k, r in self.rows(db, aid).items()},
                             {k: (self.user_ids["sa"], "SUPER_ADMIN") for k in ("1.1", "1.2", "2", "3")})
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", aid, MID)  # …and then the teacher may not overwrite the admin
            self.assertEqual(c.exception.status_code, 409)
            db.rollback()
            self.assertEqual(self.section(db, aid).score, 75)

    def test_a_manual_score_without_teil_rows_is_protected_from_teachers_too(self):
        from fastapi import HTTPException

        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            aid = self.make_attempt(db)
            exam.override_section(db, self.user(db, "sa"), aid, "SPRECHEN", 40, "Handwertung")  # the older free score
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", aid)
            self.assertEqual((c.exception.status_code, c.exception.detail), (409, "ALREADY_EVALUATED_BY_OTHER"))
            db.rollback()
            self.assertEqual((self.section(db, aid).score, self.rows(db, aid)), (40, {}))
            self.evaluate(db, "sa", aid, MID)  # the Super Admin may turn it into a Teil evaluation
            self.assertEqual(self.section(db, aid).score, 64)

    def test_open_cancelled_and_goethe_attempts_are_refused(self):
        from fastapi import HTTPException

        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            open_ = self.make_attempt(db, sprechen="OPEN")
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", open_)
            self.assertEqual((c.exception.status_code, c.exception.detail), (409, "SECTION_NOT_CLOSED"))
            db.rollback()
            cancelled = self.make_attempt(db, attempt_status="CANCELLED")
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", cancelled)
            self.assertEqual((c.exception.status_code, c.exception.detail), (409, "ATTEMPT_CANCELLED"))
            db.rollback()
            goethe = self.make_attempt(db)
            with patch.object(exam, "_is_goethe", return_value=True), self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", goethe)
            self.assertEqual((c.exception.status_code, c.exception.detail), (422, "SCHEME_NOT_FOR_GOETHE_A1"))
            db.rollback()
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", uuid.uuid4())
            self.assertEqual((c.exception.status_code, c.exception.detail), (404, "ATTEMPT_NOT_FOUND"))
            db.rollback()
            for aid in (open_, cancelled, goethe):
                self.assertEqual((self.section(db, aid).score, self.rows(db, aid)), (None, {}))

    # ---- the AI and the Super Admin's free score
    def test_an_ai_result_never_replaces_the_evaluation_of_a_person(self):
        from app.services.mock_exam import multilevel_ai as ai
        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid, MID)
            attempt, s = exam._locked_section(db, aid, "SPRECHEN")
            result = {"kind": "SPRECHEN", "scheme": "TEIL_V2", "raw": 5.0, "raw_max": 21.0, "teile": [], "needs_admin": False, "normalization": []}
            ai.store_result(db, attempt, s, result, "test-model")
            db.commit()
            s = self.section(db, aid)
            self.assertEqual((s.score, s.override_score, s.auto_score, s.score_source), (64, 64, 26, "MANUAL"))  # the AI only fills auto_score
            view = exam.admin_attempt_detail(db, aid)
            sp = {x["type"]: x for x in view["sections"]}["SPRECHEN"]
            self.assertEqual((sp["evaluation"]["score_source"], sp["evaluation"]["raw"], sp["evaluation"]["converted"]), ("MANUAL", 18.0, 64))
            self.assertEqual(sp["evaluation_full"]["scheme"], "TEIL_V2")  # the AI result itself is still there for the Super Admin

    def test_clearing_the_score_takes_the_evaluation_back_and_a_colleague_may_evaluate_again(self):
        from app.services.mock_exam import multilevel_exam_service as exam
        from app.services.mock_exam import multilevel_speaking_eval as speaking_eval

        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid, MID)
            exam.override_section(db, self.user(db, "sa"), aid, "SPRECHEN", None, "zurückgenommen")
            s = self.section(db, aid)
            self.assertEqual((s.score, s.override_score), (None, None))
            self.assertIsNone(speaking_eval.evaluation_view(db, s))  # not shown any more, the rows stay as history
            self.assertEqual(len(self.rows(db, aid)), 4)
            out = self.evaluate(db, "tc2", aid, FULL)
            self.assertEqual((out["converted"], {r.evaluator_id for r in self.rows(db, aid).values()}), (75, {self.user_ids["tc2"]}))

    def test_a_free_score_of_the_super_admin_on_top_is_marked_superseded(self):
        from fastapi import HTTPException

        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid, MID)
            detail = exam.override_section(db, self.user(db, "sa"), aid, "SPRECHEN", 50, "Korrektur")
            sp = {x["type"]: x for x in detail["sections"]}["SPRECHEN"]
            self.assertEqual((sp["score"], sp["evaluation"]["converted"], sp["evaluation"]["raw"], sp["evaluation"]["superseded"]), (50, 50, 18.0, True))
            self.assertEqual([t["score"] for t in sp["evaluation"]["teile"]], [4.0, 3.5, 5.0, 5.5])  # the Teil points stay as they were given
            with self.assertRaises(HTTPException) as c:
                self.evaluate(db, "tc", aid, MID)  # the admin's score is not the teacher's any more
            self.assertEqual(c.exception.status_code, 409)

    # ---- what the student / the teacher see
    def test_student_and_staff_views_show_the_teile_the_total_and_the_evaluator(self):
        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid, MID, feedback="Weiter so!", teil_feedback={"1.1": "kurz"})
            mine = {x["type"]: x for x in exam.results(db, self.user(db, "st"), aid)["sections"]}["SPRECHEN"]
            ev = mine["evaluation"]
            self.assertEqual((ev["scheme"], ev["score_source"], ev["raw"], ev["raw_max"], ev["converted"], ev["max_converted"]), ("TEIL_V2", "MANUAL", 18.0, 21.0, 64, 75))
            self.assertEqual([(t["teil"], t["score"], t["max"], t["percentage"]) for t in ev["teile"]],
                             [("1.1", 4.0, 5.0, 80.0), ("1.2", 3.5, 5.0, 70.0), ("2", 5.0, 5.0, 100.0), ("3", 5.5, 6.0, 91.7)])
            self.assertEqual((ev["teile"][0]["explanation"], ev["summary"], ev["feedback"]), ("kurz", "Weiter so!", "Weiter so!"))
            self.assertEqual((ev["raw_score"], ev["max_raw_score"], ev["converted_score"], ev["max_converted_score"], ev["scoring_scale_version"]),
                             (18.0, 21.0, 64, 75, scoring.OFFICIAL_SCALE))
            self.assertEqual((ev["evaluator"]["name"], ev["evaluator"]["role"]), ("Anna Lehrer", "TEACHER"))
            self.assertNotIn("id", ev["evaluator"])  # the student never gets the account id
            self.assertIsNotNone(ev["evaluated_at"])
            self.assertEqual((mine["score"], mine["score_source"], mine["awaiting_grading"]), (64, "MANUAL", False))
            staff = {x["type"]: x for x in exam.admin_attempt_detail(db, aid)["sections"]}["SPRECHEN"]["evaluation"]
            self.assertEqual(staff["evaluator"]["id"], self.user_ids["tc"])
            self.assertFalse(staff["superseded"])

    def test_group_views_pass_the_audience(self):
        from app.models.study_group import StudyGroup, StudyGroupMember
        from app.services.study_groups import multilevel

        with self.Session() as db:
            aid = self.make_attempt(db)
            self.evaluate(db, "tc", aid)
            group = StudyGroup(name=f"MSE {uuid.uuid4().hex[:4]}", level="C1", teacher_id=self.user_ids["tc"], status="active", mock_exam_level_id=self.level_id)
            db.add(group)
            db.flush()
            db.add(StudyGroupMember(group_id=group.id, user_id=self.user_ids["st"], role="student", status="active", joined_at=datetime.now(timezone.utc)))
            db.commit()

            def attempt_of(detail):
                return next(a for t in detail["tests"] for a in t["attempts"] if a["attempt_id"] == aid)

            staff = attempt_of(multilevel.student_detail(db, group, self.user_ids["st"]))["sections"]["SPRECHEN"]["evaluation"]
            own = attempt_of(multilevel.mine(db, group, self.user(db, "st")))["sections"]["SPRECHEN"]["evaluation"]
            self.assertEqual((staff["raw"], staff["converted"], staff["evaluator"]["id"]), (18.0, 64, self.user_ids["tc"]))
            self.assertEqual((own["raw"], own["converted"], own["evaluator"]["name"]), (18.0, 64, "Anna Lehrer"))
            self.assertNotIn("id", own["evaluator"])

    def test_settings_expose_the_teil_maxima(self):
        from app.services.mock_exam import multilevel_exam_service as exam

        with self.Session() as db:
            view = exam.settings_view(exam.get_settings(db))
            self.assertEqual(view["sprechen_teil_max"], {"1.1": 5.0, "1.2": 5.0, "2": 5.0, "3": 6.0})
            self.assertEqual((view["sprechen_scheme"], view["raw_max"]["SPRECHEN"]), ("TEIL_V2", 21.0))

    # ---- historical results
    def test_a_historical_result_is_shown_as_it_was_never_zero_filled(self):
        from app.models.lesson_skill import AiEvaluation
        from app.services.mock_exam import multilevel_exam_service as exam
        from app.services.mock_exam import multilevel_speaking_eval as speaking_eval

        with self.Session() as db:
            aid = self.make_attempt(db, sprechen_score=45)
            s = self.section(db, aid)
            s.auto_score, s.score_source, s.ai_raw, s.ai_raw_max, s.ai_status = 45, "AI", 11.5, 21.0, "DONE"
            old = {"kind": "SPRECHEN", "raw": 11.5, "raw_max": 21.0, "converted": 45, "max_converted": 75, "scale_version": scoring.OFFICIAL_SCALE,
                   "teile": [{"teil": "1", "title": "Teil 1 (1.1 + 1.2)", "score": 6.5, "max": 7.0}, {"teil": "2", "title": "Teil 2", "score": 5.0, "max": 7.0},
                             {"teil": "3", "title": "Teil 3", "score": 0.0, "max": 7.0}]}
            db.add(AiEvaluation(kind="ML_SECTION", submission_id=s.id, user_id=self.user_ids["st"], source="AI", status="SUCCEEDED", score=45, result=old, model="old"))
            db.commit()
            self.assertFalse(speaking_eval.has_evaluation(db, s.id))
            self.assertIsNone(speaking_eval.evaluation_view(db, self.section(db, aid)))
            ev = {x["type"]: x for x in exam.results(db, self.user(db, "st"), aid)["sections"]}["SPRECHEN"]["evaluation"]
            self.assertIsNone(ev["scheme"])  # the older 3-task result: no scheme, its own Teile 1 / 2 / 3 with the maximum 7
            self.assertEqual((ev["raw"], ev["converted"], [t["max"] for t in ev["teile"]]), (11.5, 45, [7.0, 7.0, 7.0]))
            self.assertEqual((self.section(db, aid).score, self.rows(db, aid)), (45, {}))  # no rows were invented, the score is untouched

    def test_table_constraints(self):
        from sqlalchemy.exc import IntegrityError

        from app.models.mock_speaking_teil_score import MockSpeakingTeilScore

        with self.Session() as db:
            aid = self.make_attempt(db)
            sid = self.section(db, aid).id
            now = datetime.now(timezone.utc)

            def row(**kw):
                return MockSpeakingTeilScore(section_id=sid, teil_key=kw.get("teil_key", "1.1"), points=kw.get("points", 3), max_points=kw.get("max_points", 5),
                                             evaluated_at=now)

            for bad in (row(points=5.5), row(points=-1), row(teil_key="4"), row(max_points=0)):
                db.add(bad)
                with self.assertRaises(IntegrityError):
                    db.flush()
                db.rollback()
            db.add(row())
            db.commit()
            db.add(row())  # the same Teil twice
            with self.assertRaises(IntegrityError):
                db.flush()
            db.rollback()


if __name__ == "__main__":
    unittest.main()
