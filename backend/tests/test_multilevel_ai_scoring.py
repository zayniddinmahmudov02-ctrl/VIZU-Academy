"""Multilevel AI grading + Super Admin overrides (multilevel_ai.py, multilevel_exam_service.py; owner 2026-11-28). The AI is mocked — no
network. Pure: Schreiben Teil scores (0.5 steps, ranges, literal mistakes, empty Teil = 0), Sprechen Teile 1.1 / 1.2 / 2 / 3 (0–5 / 0–5 / 0–5 /
0–6 in steps of 0.5, Aussprache / Flüssigkeit only when the audio was heard, an unrecorded Teil is 0). Against PostgreSQL (VIZU_WB_TEST_DB_URL): close →
PENDING → worker → table conversion + ai_evaluations row + GRADED + notification; override wins and survives a re-run; clear; failure is
kept and retried; a raw score in the unreadable table range waits for the admin until the table is completed; rescore script for old rows."""

import asyncio
import io
import json
import os
import tempfile
import time
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from app.services.mock_exam import multilevel_ai as ai

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")

W_PARTS = [{"key": "1.1", "title": "Teil 1.1", "max": 5.0, "task": "E-Mail an Freund", "word_limit": 50, "answer": "Ich habe keine Zeit, weil ich arbeite."},
           {"key": "1.2", "title": "Teil 1.2", "max": 7.0, "task": "Beschwerde", "word_limit": 80, "answer": "Sehr geehrte Damen und Herren, ich bin unzufrieden."},
           {"key": "2", "title": "Teil 2", "max": 24.0, "task": "Forumsbeitrag", "word_limit": 200, "answer": ""}]


def w_result(s11, s12, s2=None):
    teile = [{"teil": "1.1", "score": s11, "explanation": "gut", "criteria": [{"name": "Grammatik", "comment": "ok"}],
              "mistakes": [{"original": "weil ich arbeite", "correction": "weil ich arbeiten muss", "explanation": "Modalverb"},
                           {"original": "steht nicht im Text", "correction": "x", "explanation": "erfunden"}],
              "strengths": ["klar"], "recommendations": ["mehr Konnektoren"]},
             {"teil": "Teil 1.2", "score": s12, "explanation": "ok"}]
    if s2 is not None:
        teile.append({"teil": "2", "score": s2, "explanation": "Argumente"})
    return {"teile": teile, "summary": "Zusammenfassung", "strengths": ["a"], "mistakes": ["b"], "recommendations": ["c"]}


class TestValidation(unittest.TestCase):
    def test_schreiben(self):
        out = ai.validate_schreiben(w_result(4.3, 6), W_PARTS)
        teile = {t["teil"]: t for t in out["teile"]}
        self.assertEqual((teile["1.1"]["score"], teile["1.2"]["score"], teile["2"]["score"]), (4.5, 6.0, 0.0))  # 4.3 → 4.5; Teil 2 empty → 0
        self.assertEqual((out["raw"], out["raw_max"]), (10.5, 36.0))
        self.assertEqual([m["original"] for m in teile["1.1"]["mistakes"]], ["weil ich arbeite"])  # only quotes that are in the text
        self.assertFalse(teile["2"]["answered"])
        for bad in (w_result(5.5, 6), w_result(4, -1), {"teile": [{"teil": "1.1", "score": 3}]}, {"teile": [{"teil": "1.1", "score": "3"}, {"teil": "1.2", "score": 2}]}, []):
            with self.subTest(bad=str(bad)[:60]), self.assertRaises(ai.InvalidAIResult):
                ai.validate_schreiben(bad, W_PARTS)

    def test_sprechen_four_teile_official_raw(self):
        heard = {"pronunciation": "klar", "fluency": "flüssig"}
        parts = [{"title": "Teil 1.1", "submission": object(), "transcript": "Ich wohne in Taschkent.", "observations": heard},
                 {"title": "Teil 1.2", "submission": object(), "transcript": "Auf dem Bild sehe ich zwei Kinder.", "observations": heard},
                 {"title": "Teil 2", "submission": object(), "transcript": "Ich mag Sport sehr.", "observations": heard},
                 {"title": "Teil 3", "submission": None, "transcript": "", "observations": None}]
        raw = {"tasks": [{"task": "1.1", "score": 4.5, "explanation": "gut", "criteria": [{"key": "aussprache", "comment": "deutlich"}]},
                         {"task": "Teil 1.2", "score": 3.2},
                         {"task": "2", "score": 4.2, "mistakes": [{"original": "mag Sport", "correction": "mag den Sport"}]}]}
        out = ai.validate_sprechen(raw, parts)
        t11, t12, t2, t3 = out["teile"]
        self.assertEqual(out["scheme"], "TEIL_V2")
        self.assertEqual([(t["teil"], t["max"]) for t in out["teile"]], [("1.1", 5.0), ("1.2", 5.0), ("2", 5.0), ("3", 6.0)])
        self.assertEqual((t11["score"], t12["score"], t2["score"]), (4.5, 3.0, 4.0))  # 3.2 → 3.0, 4.2 → 4.0 (steps of 0.5)
        self.assertEqual((t3["score"], t3["answered"]), (0.0, False))  # no recording: 0, the AI is not asked
        self.assertEqual((out["raw"], out["raw_max"], out["needs_admin"]), (11.5, 21.0, False))
        self.assertEqual(len(out["normalization"]), 2)
        self.assertIn("3.2 → 3", out["normalization"][0])
        self.assertEqual(ai.scoring.speaking_raw_to_rating(out["raw"]), 45)  # 11.5 → 45 in the official table
        self.assertEqual([m["original"] for m in t2["mistakes"]], ["mag Sport"])
        for bad in ({"tasks": [{"task": "1.1", "score": 5.5}, {"task": "1.2", "score": 3}, {"task": "2", "score": 3}]},  # above the Teil maximum
                    {"tasks": [{"task": "1.1", "score": 3}]},  # Teil 1.2 / 2 were recorded and are missing
                    {"tasks": [{"task": "1", "score": 3}, {"task": "2", "score": 3}]},  # the former "Teil 1" of the 3-task scheme is not a Teil
                    {"tasks": [{"task": "1.1", "score": "4"}, {"task": "1.2", "score": 3}, {"task": "2", "score": 3}]}):
            with self.subTest(bad=str(bad)[:50]), self.assertRaises(ai.InvalidAIResult):
                ai.validate_sprechen(bad, parts)
        with self.assertRaises(ai.InvalidAIResult):  # a Teil that is none of the four stops the run
            ai.validate_sprechen({"tasks": []}, parts + [{"title": "Teil 4", "submission": None, "transcript": "", "observations": None}])

    def test_sprechen_teil_3_allows_six_the_others_five(self):
        heard = {"pronunciation": "klar", "fluency": "flüssig"}
        parts = [{"title": t, "submission": object(), "transcript": "Ich spreche.", "observations": heard} for t in ("Teil 1.1", "Teil 1.2", "Teil 2", "Teil 3")]
        full = ai.validate_sprechen({"tasks": [{"task": k, "score": m} for k, m in (("1.1", 5), ("1.2", 5), ("2", 5), ("3", 6))]}, parts)
        self.assertEqual((full["raw"], full["raw_max"]), (21.0, 21.0))
        self.assertEqual(ai.scoring.speaking_raw_to_rating(full["raw"]), 75)
        for key in ("1.1", "1.2", "2"):  # 6 is only allowed in Teil 3
            tasks = [{"task": k, "score": 6 if k == key else 3} for k in ("1.1", "1.2", "2", "3")]
            with self.subTest(teil=key), self.assertRaises(ai.InvalidAIResult):
                ai.validate_sprechen({"tasks": tasks}, parts)
        with self.assertRaises(ai.InvalidAIResult):
            ai.validate_sprechen({"tasks": [{"task": k, "score": 6.5 if k == "3" else 3} for k in ("1.1", "1.2", "2", "3")]}, parts)

    def test_sprechen_prompt_names_the_four_teile_with_their_maxima(self):
        heard = {"pronunciation": "klar", "fluency": "flüssig", "intelligibility": "gut"}
        parts = [{"title": t, "task": "Aufgabe", "submission": object(), "transcript": "Ich spreche.", "observations": heard}
                 for t in ("Teil 1.1", "Teil 1.2", "Teil 2", "Teil 3")]
        prompt = ai.sprechen_prompt(parts)
        for header in ("TOPSHIRIQ 1.1 — Teil 1.1 (0–5 ball)", "TOPSHIRIQ 1.2 — Teil 1.2 (0–5 ball)", "TOPSHIRIQ 2 — Teil 2 (0–5 ball)",
                       "TOPSHIRIQ 3 — Teil 3 (0–6 ball)"):
            self.assertIn(header, prompt)
        self.assertNotIn("0–7", prompt)

    def test_sprechen_unheard_recording_waits_for_the_admin(self):
        parts = [{"title": "Teil 1.1", "submission": object(), "transcript": "Ich heiße Ali.", "observations": None},
                 {"title": "Teil 2", "submission": None, "transcript": "", "observations": None},
                 {"title": "Teil 3", "submission": None, "transcript": "", "observations": None}]
        out = ai.validate_sprechen({"tasks": [{"task": "1.1", "score": 4}]}, parts)
        self.assertTrue(out["needs_admin"])
        self.assertEqual({c["key"] for c in out["teile"][0]["criteria"] if c["status"] == "not_assessed"}, {"aussprache", "fluessigkeit"})
        self.assertTrue(out["limitations"])


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestAiFlow(unittest.TestCase):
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
        from app.models.teil import Teil
        from app.models.user import User
        from app.models.user_entitlement import PRODUCT_MULTILEVEL_PREMIUM, UserEntitlement
        from app.models.writing_task import WritingTask
        from app.services.mock_exam import multilevel_service

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        if db.scalar(select(MockExamLevel).where(MockExamLevel.title == multilevel_service.LEVEL_TITLE)):
            db.close()
            raise unittest.SkipTest("the test database already holds a Multilevel level")
        tag = uuid.uuid4().hex[:6]
        users = {}
        for name, role in (("st", "STUDENT"), ("sa", "SUPER_ADMIN"), ("tc", "TEACHER")):
            users[name] = User(email=f"mla-{name}-{tag}@test.local", username=f"mla_{name}_{tag}", password_hash="x", is_active=True,
                               is_verified=True, is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz")
            db.add(users[name])
        db.flush()
        db.add(UserEntitlement(user_id=users["st"].id, product=PRODUCT_MULTILEVEL_PREMIUM, source="PAYMENT", granted_at=datetime.now(timezone.utc)))
        provider = CertificationProvider(name=f"MLA {tag}", code=f"MLA{tag}", is_active=True)
        db.add(provider)
        db.flush()
        level = MockExamLevel(provider_id=provider.id, level="B1–C1", title=multilevel_service.LEVEL_TITLE, is_active=True)
        db.add(level)
        db.flush()
        test = ModelTest(level_id=level.id, title="Modelltest AI", status="PUBLISHED", sort_order=1)
        db.add(test)
        db.flush()
        cls.ids = {"writing": {}, "speaking": None, "speaking_tasks": {}, "q": {}}
        for i, kind in enumerate(["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"], start=1):
            k = Kompetenz(model_test_id=test.id, type=kind, title=kind.title(), total_points=0, duration_minutes=10, sort_order=i)
            db.add(k)
            db.flush()
            titles = (["Teil 1.1", "Teil 1.2", "Teil 2"] if kind == "SCHREIBEN" else ["Teil 1.1", "Teil 1.2", "Teil 2", "Teil 3"] if kind == "SPRECHEN"
                      else ["Teil 1"])
            for n, title in enumerate(titles, start=1):
                teil = Teil(kompetenz_id=k.id, title=title, points=0, sort_order=n)
                db.add(teil)
                db.flush()
                if kind in ("LESEN", "HOEREN"):
                    content = (ReadingContent(teil_id=teil.id, content_type="TEXT", text="Text") if kind == "LESEN"
                               else ListeningContent(teil_id=teil.id, audio_url="/uploads/audio/x.mp3"))
                    db.add(content)
                    db.flush()
                    q = MockQuestion(reading_content_id=content.id if kind == "LESEN" else None, listening_content_id=content.id if kind == "HOEREN" else None,
                                     question_type="SINGLE_CHOICE", question_text="F", points=1, sort_order=1)
                    db.add(q)
                    db.flush()
                    opts = [MockQuestionOption(question_id=q.id, option_text=x, is_correct=x == "b", sort_order=j) for j, x in enumerate("ab", start=1)]
                    db.add_all(opts)
                    db.flush()
                    cls.ids["q"][kind] = (q.id, opts[1].id)
                elif kind == "SCHREIBEN":
                    w = WritingTask(teil_id=teil.id, task_text=f"Aufgabe {title}", word_limit=60, points=0)
                    db.add(w)
                    db.flush()
                    cls.ids["writing"][title] = w.id
                else:
                    sp = SpeakingTask(teil_id=teil.id, task_text="Stellen Sie sich vor.")
                    db.add(sp)
                    db.flush()
                    cls.ids["speaking_tasks"][title] = sp.id
                    if title == "Teil 1.1":
                        cls.ids["speaking"] = sp.id  # the one recording the flow tests make
        db.commit()
        cls.test_id, cls.provider_id = test.id, provider.id
        cls.user_ids = {k: u.id for k, u in users.items()}
        db.close()
        cls.tmp = tempfile.TemporaryDirectory()
        from app.services.mock_exam import multilevel_exam_service as svc

        cls.patch = patch.object(type(svc.speaking_storage), "ROOT", Path(cls.tmp.name))
        cls.patch.start()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting
        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.lesson_skill import AiEvaluation
        from app.models.user import User

        from app.models.study_group import StudyGroup

        ids = list(cls.user_ids.values())
        with cls.Session() as db:
            db.execute(delete(StudyGroup).where(StudyGroup.teacher_id.in_(ids)))
            db.execute(delete(AiEvaluation).where(AiEvaluation.kind == "ML_SECTION", AiEvaluation.user_id.in_(ids)))
            db.execute(delete(AppSetting).where(AppSetting.key == "multilevel_scoring"))
            db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_([str(i) for i in ids])))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_([str(i) for i in ids])))
            db.execute(delete(AuditLog).where(AuditLog.action == "multilevel_rescore_script"))
            db.execute(delete(User).where(User.id.in_(ids)))
            db.commit()
        cls.patch.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    def user(self, db, name):
        from app.models.user import User

        db.info.clear()
        return db.get(User, self.user_ids[name])

    def section(self, db, attempt_id, kind):
        from app.models.mock_attempt_section import MockAttemptSection

        db.expire_all()
        return db.query(MockAttemptSection).filter_by(attempt_id=attempt_id, section_type=kind).one()

    def exam_until_ai(self, db, texts=("Ich habe keine Zeit, weil ich arbeite.", "", "Meiner Meinung nach ist das wichtig.")):
        from starlette.datastructures import Headers, UploadFile

        from app.services.mock_exam import multilevel_exam_service as svc

        st = self.user(db, "st")
        att = svc.start_attempt(db, st, self.test_id)
        for kind in ("LESEN", "HOEREN"):
            svc.start_section(db, st, att.id, kind)
            q, right = self.ids["q"][kind]
            svc.save_answer(db, st, att.id, kind, q, [right])
            svc.submit_section(db, st, att.id, kind)
        svc.start_section(db, st, att.id, "SCHREIBEN")
        for title, value in zip(("Teil 1.1", "Teil 1.2", "Teil 2"), texts):
            svc.save_writing(db, st, att.id, self.ids["writing"][title], value)
        svc.submit_section(db, st, att.id, "SCHREIBEN")
        svc.start_section(db, st, att.id, "SPRECHEN")
        asyncio.run(svc.upload_recording(db, st, att.id, self.ids["speaking"],
                                         UploadFile(io.BytesIO(b"\x1aE\xdf\xa3" + b"\0" * 2048), headers=Headers({"content-type": "audio/webm"}))))
        svc.submit_section(db, st, att.id, "SPRECHEN")
        return att.id

    @staticmethod
    def fake_ai(schreiben: dict, sprechen_score: float = 5, teil: str = "1.1"):
        def call(prompt):
            if "Schreiben" in prompt:
                return schreiben, "test-model"
            crit = [{"key": k, "comment": "c"} for k, _ in ai.scoring.SPRECHEN_CRITERIA]
            return {"tasks": [{"task": teil, "score": sprechen_score, "criteria": crit, "strengths": ["s"]}], "summary": "gut"}, "test-model"
        return call

    @staticmethod
    def fake_stt(parts):
        for p in parts:
            p["transcript"], p["observations"] = ("Ich heiße Ali.", {"pronunciation": "deutlich", "fluency": "ruhig"}) if p["submission"] else ("", None)

    def test_no_transaction_stays_open_while_the_ai_works(self):
        """Production closes a connection that sits idle inside a transaction; transcription and grading take minutes."""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        from app.services.speech.speech_to_text_service import TranscriptionResult

        from app.services.mock_exam import multilevel_exam_service as svc

        fake = self.fake_ai({"teile": [{"teil": "1.1", "score": 4.5}, {"teil": "2", "score": 20}]})

        def slow_model(prompt):
            time.sleep(1.2)
            if "Schreiben" in prompt:  # the Super Admin scores the section while the model is still thinking
                with self.Session() as other:
                    svc.override_section(other, self.user(other, "sa"), aid, "SCHREIBEN", 70, "während der Bewertung")
            return fake(prompt)

        class SlowSpeechToText:
            def transcribe(self, *args, **kwargs):
                time.sleep(1.2)
                return TranscriptionResult(text="Ich heiße Ali.", language="de", duration_seconds=5, confidence=0.9, provider="test",
                                           observations={"pronunciation": "deutlich"})

        with self.Session() as db:
            aid = self.exam_until_ai(db)
            sections = [self.section(db, aid, kind).id for kind in ("SCHREIBEN", "SPRECHEN")]
        strict = create_engine(DB_URL, connect_args={"options": "-c idle_in_transaction_session_timeout=500"})
        try:
            # like the worker's sessions (app.db.session.WorkerSessionLocal); only the outside services are faked
            with sessionmaker(bind=strict, autoflush=False, expire_on_commit=False)() as db, \
                    patch("app.services.lesson_skills.ai_evaluation.call_gemini_json", slow_model), \
                    patch("app.services.speech.speech_to_text_service.SpeechToTextService", SlowSpeechToText):
                for section_id in sections:
                    self.assertEqual(ai.claim(db, section_id), section_id)
                    self.assertEqual(ai.run_claimed(db, section_id), "DONE")
        finally:
            strict.dispose()
        with self.Session() as db:  # the result arrived and did not overwrite what the Super Admin set meanwhile
            w = self.section(db, aid, "SCHREIBEN")
            self.assertEqual((w.auto_score, w.score, w.score_source, w.override_score), (58, 70, "MANUAL", 70))

    def test_full_ai_flow_override_rerun_failure(self):
        from sqlalchemy import select

        from app.models.lesson_skill import AiEvaluation
        from app.models.mock_test_attempt import MockTestAttempt
        from app.models.notification import Notification
        from app.services.mock_exam import multilevel_exam_service as svc

        with self.Session() as db:
            aid = self.exam_until_ai(db)
            self.assertEqual((self.section(db, aid, "SCHREIBEN").ai_status, self.section(db, aid, "SPRECHEN").ai_status), ("PENDING", "PENDING"))
            # Teil 1.1 4.5 + 1.2 0 (empty, not asked) + Teil 2 20 = 24.5 → 58 in the official table (24.1–24.5);
            # Sprechen: Teil 1.1 = 5 (its maximum), Teile 1.2 / 2 / 3 not recorded = 0 → raw 5 / 21 → 26 in the official Speaking table
            with patch.object(ai, "_call", self.fake_ai({"teile": [{"teil": "1.1", "score": 4.5}, {"teil": "2", "score": 20}]})), \
                    patch.object(ai, "_transcribe", self.fake_stt):
                self.assertGreaterEqual(ai.tick(db), 2)
            w, sp = self.section(db, aid, "SCHREIBEN"), self.section(db, aid, "SPRECHEN")
            self.assertEqual((w.ai_raw, w.auto_score, w.score, w.score_source, w.ai_status, w.ai_runs), (24.5, 58, 58, "AI", "DONE", 1))
            self.assertEqual((sp.ai_raw, sp.ai_raw_max, sp.score, sp.score_source), (5.0, 21.0, 26, "AI"))
            attempt = db.get(MockTestAttempt, aid)
            self.assertEqual((attempt.status, attempt.total_score), ("GRADED", 75 + 75 + 58 + 26))
            sev = {s["type"]: s for s in svc.results(db, self.user(db, "st"), aid)["sections"]}["SPRECHEN"]["evaluation"]
            self.assertEqual((sev["raw_score"], sev["max_raw_score"], sev["converted_score"], sev["max_converted_score"], sev["scoring_scale_version"]),
                             (5.0, 21.0, 26, 75, ai.scoring.OFFICIAL_SCALE))
            self.assertEqual((sev["scheme"], [t["teil"] for t in sev["teile"]], [t["max"] for t in sev["teile"]]),
                             ("TEIL_V2", ["1.1", "1.2", "2", "3"], [5.0, 5.0, 5.0, 6.0]))
            self.assertTrue(db.scalar(select(Notification).where(Notification.user_id == self.user_ids["st"],
                                                                 Notification.link_path == f"/vorbereitung/multilevel/ergebnis/{aid}")))
            res = svc.results(db, self.user(db, "st"), aid)
            ev = {s["type"]: s for s in res["sections"]}["SCHREIBEN"]["evaluation"]
            self.assertEqual((ev["raw"], ev["converted"], len(ev["teile"])), (24.5, 58, 3))
            self.assertNotIn("model", ev)

            # Super Admin override: wins, kept through an AI re-run, cleared again
            sa = self.user(db, "sa")
            svc.override_section(db, sa, aid, "SCHREIBEN", 70, "Prüfer-Korrektur")
            self.assertEqual((self.section(db, aid, "SCHREIBEN").score, self.section(db, aid, "SCHREIBEN").score_source), (70, "MANUAL"))
            svc.request_reevaluation(db, sa, aid, "SCHREIBEN")
            with patch.object(ai, "_call", self.fake_ai({"teile": [{"teil": "1.1", "score": 5}, {"teil": "2", "score": 22}]})):
                self.assertGreaterEqual(ai.tick(db), 1)
            w = self.section(db, aid, "SCHREIBEN")
            self.assertEqual((w.auto_score, w.score, w.score_source, w.ai_runs), (63, 70, "MANUAL", 2))  # 27.0 → 63, the override stays
            svc.override_section(db, sa, aid, "SCHREIBEN", None, "Korrektur zurückgenommen")
            w = self.section(db, aid, "SCHREIBEN")
            self.assertEqual((w.score, w.score_source, w.override_score), (w.auto_score, "AI", None))

            # a failing AI run is kept, nothing else changes, it is retried later
            svc.request_reevaluation(db, sa, aid, "SCHREIBEN")
            with patch.object(ai, "_call", side_effect=RuntimeError("network down")):
                ai.tick(db)
            w = self.section(db, aid, "SCHREIBEN")
            self.assertEqual((w.ai_status, w.score, w.ai_runs), ("FAILED", w.auto_score, 3))
            history = svc.admin_attempt_detail(db, aid)
            hist = {s["type"]: s["history"] for s in history["sections"]}["SCHREIBEN"]
            self.assertEqual([h["source"] + "/" + h["status"] for h in hist],
                             ["AI/FAILED", "MANUAL_OVERRIDE/SUCCEEDED", "AI/SUCCEEDED", "MANUAL_OVERRIDE/SUCCEEDED", "AI/SUCCEEDED"])
            self.assertEqual((hist[3]["old_score"], hist[3]["new_score"], hist[3]["reason"], hist[3]["actor"]), (58, 70, "Prüfer-Korrektur", sa.username))
            rows = db.scalars(select(AiEvaluation).where(AiEvaluation.kind == "ML_SECTION")).all()
            self.assertTrue(all(r.user_id == self.user_ids["st"] for r in rows))

    def test_raw_in_the_unreadable_range_waits_for_the_admin(self):
        from app.models.mock_test_attempt import MockTestAttempt
        from app.services.mock_exam import multilevel_exam_service as svc

        with self.Session() as db:
            aid = self.exam_until_ai(db)
            # 1.1 3 + 2 16 = 19.0 → the table has no row for 16.6–22.0
            with patch.object(ai, "_call", self.fake_ai({"teile": [{"teil": "1.1", "score": 3}, {"teil": "2", "score": 16}]})), \
                    patch.object(ai, "_transcribe", self.fake_stt):
                ai.tick(db)
            w = self.section(db, aid, "SCHREIBEN")
            self.assertEqual((w.ai_raw, w.auto_score, w.score, w.ai_status), (19.0, None, None, "NEEDS_ADMIN"))
            self.assertEqual(db.get(MockTestAttempt, aid).result_level, "PENDING")
            detail = svc.admin_attempt_detail(db, aid)
            self.assertTrue({s["type"]: s for s in detail["sections"]}["SCHREIBEN"]["conversion_missing"])
            # the Super Admin completes the table → the stored raw score is converted, nothing else is asked from the AI
            rows = svc.get_settings(db)["schreiben_table"] + [[18.6, 19.0, 46]]
            out = svc.update_settings(db, self.user(db, "sa"), schreiben_table=rows)
            self.assertGreaterEqual(out["results_changed"], 1)
            self.assertIn([17.0, 18.5], out["schreiben_missing"])
            w = self.section(db, aid, "SCHREIBEN")
            self.assertEqual((w.score, w.ai_status, w.score_source), (46, "DONE", "AI"))
            self.assertEqual(db.get(MockTestAttempt, aid).status, "GRADED")
            svc.update_settings(db, self.user(db, "sa"), schreiben_table=[list(r) for r in svc.scoring.DEFAULT_SCHREIBEN_TABLE])

    def test_group_teacher_sees_ai_result_and_hears_only_members(self):
        from fastapi import HTTPException
        from sqlalchemy import select

        from app.models.model_test import ModelTest
        from app.models.study_group import StudyGroup, StudyGroupMember
        from app.services.mock_exam import multilevel_exam_service as svc
        from app.services.study_groups import multilevel

        with self.Session() as db:
            aid = self.exam_until_ai(db)
            with patch.object(ai, "_call", self.fake_ai({"teile": [{"teil": "1.1", "score": 4}, {"teil": "2", "score": 18}]})), \
                    patch.object(ai, "_transcribe", self.fake_stt):
                ai.tick(db)
            level_id = db.get(ModelTest, self.test_id).level_id
            now = datetime.now(timezone.utc)
            groups = []
            for members in ((self.user_ids["st"],), ()):
                g = StudyGroup(name=f"ML AI {uuid.uuid4().hex[:4]}", level="C1", teacher_id=self.user_ids["tc"], status="active", mock_exam_level_id=level_id)
                db.add(g)
                db.flush()
                for uid in members:
                    db.add(StudyGroupMember(group_id=g.id, user_id=uid, role="student", status="active", joined_at=now))
                groups.append(g)
            db.commit()
            mine, other = groups
            detail = multilevel.student_detail(db, mine, self.user_ids["st"])
            attempt = next(a for t in detail["tests"] for a in t["attempts"] if a["attempt_id"] == aid)
            self.assertEqual(attempt["sections"]["SCHREIBEN"]["evaluation"]["raw"], 22.0)  # the AI explanation reaches the teacher
            self.assertEqual(attempt["writings"][0]["answer_text"], "Ich habe keine Zeit, weil ich arbeite.")
            sub_id = attempt["recordings"][0]["submission_id"]
            path, media = multilevel.recording(db, self.user(db, "tc"), mine, sub_id)
            self.assertTrue(path.is_file() and media == "audio/webm")
            with self.assertRaises(HTTPException) as c:
                multilevel.recording(db, self.user(db, "tc"), other, sub_id)  # the student is not in that group
            self.assertEqual(c.exception.status_code, 404)
            self.assertTrue(db.scalar(select(StudyGroup.id).where(StudyGroup.id == mine.id)))
            self.assertIsNotNone(svc)

    def test_raw_score_override_uses_the_official_tables(self):
        from fastapi import HTTPException

        from app.services.mock_exam import multilevel_exam_service as svc

        with self.Session() as db:
            aid = self.exam_until_ai(db)
            sa = self.user(db, "sa")
            svc.override_section(db, sa, aid, "SPRECHEN", None, "Zweitbewertung", raw=18.5)
            sp = self.section(db, aid, "SPRECHEN")
            self.assertEqual((sp.score, sp.override_score, sp.score_source), (65, 65, "MANUAL"))  # 18.5 → 65
            hist = {s["type"]: s["history"] for s in svc.admin_attempt_detail(db, aid)["sections"]}["SPRECHEN"][0]
            self.assertEqual((hist["raw"], hist["raw_max"], hist["new_score"], hist["scale_version"]), (18.5, 21.0, 65, ai.scoring.OFFICIAL_SCALE))
            svc.override_section(db, sa, aid, "SPRECHEN", None, "Tippfehler", raw=10.3)  # not a 0.5 step: normalized + recorded
            hist = {s["type"]: s["history"] for s in svc.admin_attempt_detail(db, aid)["sections"]}["SPRECHEN"][0]
            self.assertEqual((hist["raw"], hist["new_score"]), (10.5, 42))
            self.assertIn("10.3", hist["normalization"])
            for args, code in (((None, "x", None, 19.0), "CONVERSION_MISSING"),  # Schreiben raw in the unreadable range: give the final score
                               ((70, "x", None, 30.0), "RAW_SCORE_MISMATCH"), ((None, "x", None, 40.0), "INVALID_RAW"),
                               ((None, "x", None, -1.0), "INVALID_RAW")):
                with self.subTest(code=code), self.assertRaises(HTTPException) as c:
                    svc.override_section(db, sa, aid, "SCHREIBEN", args[0], "Grund " + args[1], args[2], raw=args[3])
                self.assertTrue(c.exception.detail.startswith(code), c.exception.detail)
                db.rollback()
            svc.override_section(db, sa, aid, "SCHREIBEN", 46, "Bewertung von Hand", raw=19.0)
            self.assertEqual(self.section(db, aid, "SCHREIBEN").score, 46)
            with self.assertRaises(HTTPException) as c:
                svc.override_section(db, sa, aid, "LESEN", None, "nein", raw=10)
            self.assertEqual(c.exception.detail, "RAW_ONLY_FOR_SCHREIBEN_SPRECHEN")
            db.rollback()
            # the worker never replaces a manual score (an AI run only updates auto_score)
            with patch.object(ai, "_call", self.fake_ai({"teile": [{"teil": "1.1", "score": 5}, {"teil": "2", "score": 22}]})), \
                    patch.object(ai, "_transcribe", self.fake_stt):
                ai.tick(db)
            sp = self.section(db, aid, "SPRECHEN")
            self.assertEqual((sp.score, sp.auto_score, sp.score_source), (42, 26, "MANUAL"))  # the AI's Teil 1.1 = 5 → raw 5 → 26 only fills auto_score

    def test_speaking_rescore_dry_run_then_apply(self):
        from sqlalchemy import select

        from uuid import UUID

        from app.models.lesson_skill import AiEvaluation
        from app.scripts import multilevel_speaking_rescore as rescore
        from app.services.mock_exam import multilevel_exam_service as svc

        with self.Session() as db:
            old_id = self.exam_until_ai(db)
            manual_id = self.exam_until_ai(db)
            # an old result of the former scheme (6 criteria × 0–5 per Teil, linear 24 / 120 → 15) and a manual score
            sp = self.section(db, old_id, "SPRECHEN")
            sp.ai_raw, sp.ai_raw_max, sp.auto_score, sp.score, sp.score_source, sp.ai_status = 24.0, 120.0, 15, 15, "AI", "DONE"
            db.add(AiEvaluation(kind="ML_SECTION", submission_id=sp.id, user_id=self.user_ids["st"], source="AI", status="SUCCEEDED", score=15,
                                result={"kind": "SPRECHEN", "raw": 24.0, "raw_max": 120.0, "converted": 15, "teile": []}, model="old"))
            db.commit()  # (section() expires everything: save first)
            mp = self.section(db, manual_id, "SPRECHEN")
            mp.override_score, mp.score, mp.score_source, mp.ai_status = 50, 50, "MANUAL", "DONE"
            db.commit()
            sp_id, mp_id = str(sp.id), str(mp.id)
            with tempfile.TemporaryDirectory() as tmp, patch.object(ai, "_call", self.fake_ai({}, sprechen_score=4.5)), \
                    patch.object(ai, "_transcribe", self.fake_stt):
                report = Path(tmp) / "report.json"
                plan = rescore.build_plan(db, report)
                item = next(i for i in plan["items"] if i["section_id"] == sp_id)
                self.assertEqual((item["old"]["score"], item["new"]["raw"], item["new"]["converted"]), (15, 4.5, 24))  # 4.5 → 24
                self.assertIn(mp_id, [p["section_id"] for p in plan["protected"]])  # manual: never evaluated
                self.assertNotIn(mp_id, [i["section_id"] for i in plan["items"]])
                self.assertEqual(self.section(db, old_id, "SPRECHEN").score, 15)  # dry run: nothing written
                self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["plan_id"], plan["plan_id"])
                with self.assertRaises(RuntimeError):
                    rescore.apply_plan(db, "wrong", report, Path(tmp))
                done = rescore.apply_plan(db, plan["plan_id"], report, Path(tmp))
                self.assertGreaterEqual(done["changed"], 1)
                self.assertTrue(Path(done["backup"]).exists())
                sp = self.section(db, old_id, "SPRECHEN")
                self.assertEqual((sp.ai_raw, sp.ai_raw_max, sp.score, sp.score_source), (4.5, 21.0, 24, "AI"))
                self.assertEqual(self.section(db, manual_id, "SPRECHEN").score, 50)  # protected
                latest = db.scalar(select(AiEvaluation).where(AiEvaluation.submission_id == sp.id).order_by(AiEvaluation.created_at.desc()).limit(1))
                self.assertEqual((latest.result["scale_version"], latest.result["converted"]), (ai.scoring.OFFICIAL_SCALE, 24))
                self.assertIn("historical rescore", latest.result["source_note"])
                again = rescore.build_plan(db, Path(tmp) / "again.json")
                self.assertNotIn(sp_id, [i["section_id"] for i in again["items"]])  # already on the new scale
                # a section that changed after the plan stops the apply
                plan2_sections = [i["section_id"] for i in again["items"]]
                if plan2_sections:
                    s2 = db.get(type(sp), UUID(plan2_sections[0]))
                    s2.ai_status = "FAILED"
                    db.commit()
                    with self.assertRaises(RuntimeError):
                        rescore.apply_plan(db, again["plan_id"], Path(tmp) / "again.json", Path(tmp))
            self.assertIsNotNone(svc)

    def test_speaking_rescore_waits_on_rate_limit_and_reuses_unchanged_results(self):
        from app.scripts import multilevel_speaking_rescore as rescore

        with self.Session() as db:
            att = self.exam_until_ai(db)
            sp = self.section(db, att, "SPRECHEN")
            sp.ai_raw, sp.ai_raw_max, sp.auto_score, sp.score, sp.score_source, sp.ai_status = 24.0, 120.0, 15, 15, "AI", "DONE"
            db.commit()
            sp_id = str(sp.id)
            calls, waited = {"n": 0}, []

            def busy_once(parts):  # the first transcription meets Gemini's per-minute limit (seen live 2026-11-28)
                calls["n"] += 1
                if calls["n"] == 1:
                    raise RuntimeError("Gemini transcription failed: HTTP Error 429: Too Many Requests")
                self.fake_stt(parts)

            with tempfile.TemporaryDirectory() as tmp:
                first_file = Path(tmp) / "first.json"
                with patch.object(ai, "_call", self.fake_ai({}, sprechen_score=5)), patch.object(ai, "_transcribe", busy_once):
                    first = rescore.build_plan(db, first_file, waits=(7,), sleep=waited.append)
                self.assertEqual((first["errors"], waited), (0, [7]))  # waited once, then asked again
                item = next(i for i in first["items"] if i["section_id"] == sp_id)
                self.assertEqual((item["new"]["raw"], item["new"]["converted"]), (5.0, 26))  # 5 → 26
                no_ai = patch.object(ai, "_call", side_effect=AssertionError("no AI call")), patch.object(ai, "_transcribe", side_effect=AssertionError("no AI call"))
                with no_ai[0], no_ai[1]:
                    second = rescore.build_plan(db, Path(tmp) / "second.json", reuse=first_file)
                self.assertEqual((second["errors"], second["reused"]), (0, len(first["items"])))  # nothing evaluated again
                self.assertEqual(next(i for i in second["items"] if i["section_id"] == sp_id)["new"], item["new"])
                self.assertEqual(second["plan_id"], first["plan_id"])
                sp = self.section(db, att, "SPRECHEN")
                sp.ai_raw = 30.0  # changed after the first report → its old result is not reused
                db.commit()
                with no_ai[0], no_ai[1]:
                    third = rescore.build_plan(db, Path(tmp) / "third.json", reuse=first_file)
                changed = next(i for i in third["items"] if i["section_id"] == sp_id)
                self.assertIn("error", changed)  # it was evaluated again (here: the AI is blocked)
                self.assertEqual(third["reused"], len(first["items"]) - 1)
                self.assertEqual(self.section(db, att, "SPRECHEN").score, 15)  # dry runs: nothing written

    def test_rescore_script_on_rows_from_before(self):
        from app.models.mock_attempt_section import MockAttemptSection
        from app.models.mock_test_attempt import MockTestAttempt
        from app.scripts import multilevel_rescore
        from app.services.mock_exam import multilevel_exam_service as svc

        with self.Session() as db:
            aid = self.exam_until_ai(db)
            # make it look like an attempt from before the AI: Lesen by the old linear rule, Sprechen graded by a person on the section,
            # Schreiben never graded on the section but one submission scored by a teacher in the old per-task review
            from app.models.mock_writing_submission import MockWritingSubmission

            for s in db.query(MockAttemptSection).filter_by(attempt_id=aid):
                s.score_source, s.auto_score, s.ai_status = None, None, None
                if s.section_type == "LESEN":
                    s.raw_points, s.raw_max, s.score, s.level = 26, 35, 56, "B2"
                elif s.section_type == "SPRECHEN":
                    s.score, s.graded_by = 40, self.user_ids["sa"]
            db.query(MockWritingSubmission).filter_by(attempt_id=aid).first().teacher_score = 8
            db.commit()
            plan = multilevel_rescore.build_plan(db)
            self.assertIn(str(aid), plan["attempt_ids"])
            self.assertEqual(self.section(db, aid, "LESEN").score, 56)  # plan is read-only
            for key in ("LESEN score changed", "SPRECHEN kept as manual score", "SCHREIBEN left for the Super Admin (a teacher scored a submission)"):
                self.assertGreaterEqual(plan["counts"].get(key, 0), 1, key)
            with tempfile.TemporaryDirectory() as tmp:
                done = multilevel_rescore.apply_plan(db, plan["plan_id"], Path(tmp))
                snap = json.loads(Path(done["backup"]).read_text(encoding="utf-8"))
                self.assertTrue(any(s["attempt_id"] == str(aid) and s["section_type"] == "LESEN" and s["score"] == 56 for s in snap["sections"]))
            les, sch, spr = (self.section(db, aid, k) for k in ("LESEN", "SCHREIBEN", "SPRECHEN"))
            self.assertEqual((les.score, les.score_source), (63, "AUTO"))  # 26 / 35 → 63 in the table
            self.assertEqual((spr.score, spr.override_score, spr.score_source), (40, 40, "MANUAL"))
            self.assertEqual((sch.ai_status, sch.score), ("NEEDS_ADMIN", None))  # the AI never replaces the teacher's score
            self.assertIsNone(ai.claim(db, sch.id))  # and the worker does not pick it up
            detail = svc.admin_attempt_detail(db, aid)
            self.assertEqual(sorted(w["teacher_score"] for w in detail["writings"] if w["teacher_score"] is not None), [8])
            self.assertEqual(db.get(MockTestAttempt, aid).result_level, "PENDING")
            self.assertEqual(multilevel_rescore.build_plan(db)["attempts"], 0)  # idempotent
            self.assertEqual(svc.get_settings(db)["bands"], svc.scoring.DEFAULT_BANDS)


if __name__ == "__main__":
    unittest.main()
