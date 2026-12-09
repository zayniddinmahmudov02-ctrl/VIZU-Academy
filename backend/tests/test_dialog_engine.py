"""VIZU Dialog engine, API guards and admin against the real database (VIZU_WB_TEST_DB_URL). Speech-to-text, text-to-speech and pronunciation providers are mocked: no test makes a
real or paid call. Topics are copies of the shipped A1 scripts under a per-run slug and are deleted afterwards (cascades remove sessions and attempts)."""

import copy
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from fastapi import HTTPException

from app.services.dialog import audio, config, providers, settings_store
from app.services.dialog.content import TOPICS
from app.services.dialog.providers import Heard

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
WAV = audio.pcm_to_wav(b"\x01\x02" * 16000, 16000)


def rid() -> str:
    return uuid.uuid4().hex


@unittest.skipUnless(DB_URL, "needs a migrated test database (VIZU_WB_TEST_DB_URL)")
class DialogDbCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=10), expire_on_commit=False)
        cls.tag = uuid.uuid4().hex[:6]
        cls.user_ids, cls.slugs = [], []
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.dialog import DialogSetting, DialogTopic
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(DialogTopic).where(DialogTopic.slug.in_(cls.slugs)))
            db.execute(delete(DialogSetting))
            db.commit()
            try:
                db.execute(delete(User).where(User.id.in_(cls.user_ids)))
                db.commit()
            except Exception:  # noqa: BLE001
                db.rollback()
        cls.tmp.cleanup()

    def setUp(self):
        settings_store.reset_throttles()
        for patcher in (mock.patch.object(providers.local_tts, "available", return_value=False), mock.patch.object(providers.settings, "GEMINI_API_KEY", ""), mock.patch.object(providers.settings, "OPENAI_API_KEY", ""),
                        mock.patch.object(providers.settings, "GOOGLE_TTS_API_KEY", ""), mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", ""),
                        mock.patch("app.services.dialog.tutor.settings.GEMINI_API_KEY", ""), mock.patch("app.services.dialog.tts.ROOT", Path(self.tmp.name) / "tts")):
            patcher.start()
            self.addCleanup(patcher.stop)

    # ---- helpers
    def user(self, db, role="STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"dlg-{tag}@test.local", username=f"dlg_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False, role=role, is_banned=False, preferred_language="uz")
        db.add(u)
        db.commit()
        self.user_ids.append(u.id)
        return u

    def topic(self, db, index=0, publish=True):
        from app.services.dialog import seed

        topic = copy.deepcopy(TOPICS[index])
        topic["slug"] = f"{topic['slug']}-{self.tag}-{uuid.uuid4().hex[:4]}"
        seed.apply(db, [topic], publish=publish)
        self.slugs.append(topic["slug"])
        return topic

    @staticmethod
    def stt(*texts, confidence=0.9, observations=None):
        """Mock the recogniser: it 'hears' the given texts one after the other (the last one repeats)."""
        queue = list(texts)

        def fake(data, mime, chosen=""):
            text = queue.pop(0) if len(queue) > 1 else queue[0]
            return Heard(text, confidence, "fake:stt", observations)

        return mock.patch.object(providers, "transcribe", side_effect=fake)

    def say(self, db, user, view, text, **kw):
        """Answer the pending student turn by voice with `text` (mocked recogniser)."""
        from app.services.dialog import engine

        turn = view["student_turn"]
        with self.stt(text, **kw):
            return engine.submit(db, user, view["session"]["id"], turn["position"], rid(), upload=(WAV, "audio/wav"), duration_ms=1800)

    def perfect(self, topic, turn):
        raw = next(t for t in topic["turns"] if t["position"] == turn["position"])
        return raw["text_de"].replace("{", "").replace("}", "")


class TestFullDialogues(DialogDbCase):
    def test_all_five_topics_can_be_completed_and_are_scored_by_the_server(self):
        from app.services.dialog import engine

        for index in range(5):
            with self.Session() as db:
                user, topic = self.user(db), self.topic(db, index)
                view = engine.start(db, user, topic["slug"])
                self.assertEqual(view["session"]["status"], "active")
                self.assertTrue(view["pending_bot"], "the bot speaks first")
                total = view["session"]["progress"]["student_turns"]
                done = 0
                while view.get("student_turn"):
                    result = self.say(db, user, view, self.perfect(topic, view["student_turn"]))
                    self.assertTrue(result["accepted"], (topic["slug"], view["student_turn"], result["feedback"]))
                    done += 1
                    if result["completed"]:
                        view = {"student_turn": None}
                        break
                    view = {"session": view["session"], "student_turn": result["next"]["student_turn"]}
                self.assertEqual(done, total)
                self.assertTrue(result["completed"])
                self.assertEqual((result["score"], result["report"]["completion_percent"], result["report"]["correct_first_try"]), (100, 100, total))
                self.assertEqual(result["say_after"], ["phrase-done"])
                self.assertEqual(result["next"]["student_turn"], None)
                self.assertTrue(result["next"]["bot_turns"], "the farewell of the bot comes with the last answer")
                self.assertTrue(result["report"]["words_learned"])
                self.assertEqual(result["report"]["pronunciation"]["basis"], "recognition_match")
                self.assertIsNone(result["report"]["pronunciation"]["provider_avg"], "no provider measured pronunciation: no number is invented")
                self.assertFalse(result["report"]["pronunciation"]["phoneme_level"])

    def test_progress_is_written_only_by_the_server_on_completion_and_accumulates(self):
        from sqlalchemy import select

        from app.models.dialog import DialogProgress
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic = self.user(db), self.topic(db, 4)
            for run in (1, 2):
                view = engine.start(db, user, topic["slug"])
                self.assertEqual(db.execute(select(DialogProgress).where(DialogProgress.user_id == user.id)).scalar_one_or_none() is None, run == 1)
                while view.get("student_turn"):
                    out = self.say(db, user, view, self.perfect(topic, view["student_turn"]))
                    view = {"session": view["session"], "student_turn": out["next"]["student_turn"]}
            progress = db.execute(select(DialogProgress).where(DialogProgress.user_id == user.id)).scalar_one()
            self.assertEqual((progress.completions, progress.best_score, progress.last_score), (2, 100, 100))
            listing = {t["slug"]: t for t in engine.list_topics(db, user)}[topic["slug"]]
            self.assertEqual((listing["completions"], listing["best_score"], listing["active"]), (2, 100, None))


class TestTurnFlow(DialogDbCase):
    def start(self, db, index=0):
        from app.services.dialog import engine

        user, topic = self.user(db), self.topic(db, index)
        return user, topic, engine.start(db, user, topic["slug"])

    def test_first_view_has_bot_lines_then_the_first_student_turn_without_answer_keys(self):
        import json

        with self.Session() as db:
            _, topic, view = self.start(db)
            self.assertEqual([b["position"] for b in view["pending_bot"]], [1])
            self.assertEqual((view["student_turn"]["position"], view["student_turn"]["kind"]), (2, "repeat"))
            self.assertEqual(view["student_turn"]["target_de"], "Hallo, VIZU-Bot! Wie geht's?")
            blob = json.dumps(view, ensure_ascii=False)
            for secret in ("accepted", "Ich heiße {name}", "templates", "pron_config"):
                self.assertNotIn(secret, blob)
            self.assertEqual(view["voice"]["server_audio"], False)

    def test_personalised_answers_fill_slots_and_the_bot_uses_them(self):
        with self.Session() as db:
            user, topic, view = self.start(db)
            view = {"session": view["session"], "student_turn": self.say(db, user, view, "Hallo VIZU-Bot, wie geht es dir?")["next"]["student_turn"]}
            self.assertEqual((view["student_turn"]["kind"], view["student_turn"]["target_de"]), ("answer", None), "the model answer is not shown before the student tries")
            out = self.say(db, user, view, "Mein Name ist Dilnoza")
            self.assertTrue(out["accepted"])
            self.assertIn("Dilnoza", out["next"]["bot_turns"][0]["text_de"])
            self.assertIn("Dilnoza", out["next"]["bot_turns"][0]["text_de"])
            age = self.say(db, user, {"session": view["session"], "student_turn": out["next"]["student_turn"]}, "Ich bin zwanzig Jahre alt")
            self.assertTrue(age["accepted"])
            self.assertEqual(age["next"]["student_turn"]["instruction_uz"][:6], "Davlat")

    def test_without_a_name_the_bot_uses_the_fallback_wording(self):
        with self.Session() as db:
            user, topic, view = self.start(db)
            out = self.say(db, user, view, "Hallo VIZU-Bot, wie geht es dir?")
            out = self.say(db, user, {"session": view["session"], "student_turn": out["next"]["student_turn"]}, "Ich bin Anna")
            self.assertIn("Anna", out["next"]["bot_turns"][0]["text_de"])

    def test_weak_pronunciation_retries_with_the_bot_saying_the_sentence_and_assists_after_the_limit(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            sid, pos = view["session"]["id"], view["student_turn"]["position"]
            first = self.say(db, user, view, "Halo VIZU Bot")  # two words missing: more than the one small flaw that is forgiven (allowed_errors = 1)
            self.assertEqual((first["outcome"], first["accepted"], first["advance"]), (config.RETRY_PRONUNCIATION, False, False))
            self.assertEqual(first["say"], ["phrase-retry", f"target-{pos}"])
            self.assertEqual((first["retry"]["used"], first["retry"]["max"], first["retry"]["remaining"]), (1, 3, 2))
            self.assertEqual(first["show"]["target_de"], "Hallo, VIZU-Bot! Wie geht's?")
            self.assertEqual(engine.get(db, user, sid)["student_turn"]["position"], pos, "a failed attempt never moves the dialogue")
            self.assertTrue(first["feedback"]["words"])
            self.say(db, user, view, "Halo VIZU Bot")
            third = self.say(db, user, view, "Halo")
            self.assertEqual((third["outcome"], third["advance"], third["say"]), (config.ASSISTED, True, [f"target-{pos}", "phrase-no_problem"]))
            self.assertEqual(third["next"]["student_turn"]["position"], pos + 2)
            self.assertEqual(engine.get(db, user, sid)["session"]["progress"]["turns_done"], 1)

    def test_a_per_topic_threshold_changes_the_retry_limit(self):
        from app.models.dialog import DialogTopic
        from sqlalchemy import select

        with self.Session() as db:
            user, topic, view = self.start(db)
            row = db.execute(select(DialogTopic).where(DialogTopic.slug == topic["slug"])).scalar_one()
            row.pron_config = {"max_retries": 1}
            db.commit()
            out = self.say(db, user, view, "Das Wetter ist heute schön")
            self.assertEqual((out["outcome"], out["advance"]), (config.ASSISTED, True))

    def test_unclear_audio_asks_to_speak_again_and_is_not_a_retry(self):
        with self.Session() as db:
            user, topic, view = self.start(db)
            low = self.say(db, user, view, "Hallo VIZU-Bot, wie geht's?", confidence=0.05)
            self.assertEqual((low["outcome"], low["say"], low["retry"]["used"]), (config.RETRY_AUDIO, ["phrase-speak_again"], 0))
            silent = self.say(db, user, view, "")
            self.assertEqual(silent["outcome"], config.RETRY_AUDIO)
            self.assertTrue(self.say(db, user, view, "Hallo VIZU-Bot, wie geht's?")["accepted"])

    def test_speech_recognition_failure_stores_nothing_and_can_be_retried(self):
        from sqlalchemy import func, select

        from app.models.dialog import DialogAttempt
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            with mock.patch.object(providers, "transcribe", side_effect=providers.ProviderError("HTTP 503")):
                with self.assertRaises(HTTPException) as ctx:
                    engine.submit(db, user, view["session"]["id"], view["student_turn"]["position"], rid(), upload=(WAV, "audio/wav"))
            self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (503, "STT_UNAVAILABLE"))
            self.assertEqual(db.execute(select(func.count()).select_from(DialogAttempt).where(DialogAttempt.user_id == user.id)).scalar_one(), 0)
            self.assertTrue(self.say(db, user, view, "Hallo VIZU-Bot, wie geht's?")["accepted"])

    def test_bad_uploads_are_rejected_before_any_provider_is_called(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            with mock.patch.object(providers, "transcribe") as called:
                for data, mime, code in ((b"not audio" * 200, "audio/wav", "AUDIO_FORMAT_UNSUPPORTED"), (WAV, "text/html", "AUDIO_TYPE_MISMATCH"), (b"x", "audio/wav", "AUDIO_TOO_SHORT")):
                    with self.assertRaises(HTTPException) as ctx:
                        engine.submit(db, user, view["session"]["id"], view["student_turn"]["position"], rid(), upload=(data, mime))
                    self.assertEqual(ctx.exception.detail, code)
            called.assert_not_called()

    def test_a_repeated_request_id_returns_the_stored_result_without_a_second_evaluation(self):
        from sqlalchemy import func, select

        from app.models.dialog import DialogAttempt
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            request_id, sid, pos = rid(), view["session"]["id"], view["student_turn"]["position"]
            with self.stt("Hallo VIZU-Bot, wie geht's?") as stt:
                first = engine.submit(db, user, sid, pos, request_id, upload=(WAV, "audio/wav"))
                again = engine.submit(db, user, sid, pos, request_id, upload=(WAV, "audio/wav"))
            self.assertEqual(stt.call_count, 1, "no second speech-to-text call")
            self.assertTrue(again["replayed"])
            self.assertEqual({k: v for k, v in again.items() if k != "replayed"}, first)
            self.assertEqual(db.execute(select(func.count()).select_from(DialogAttempt).where(DialogAttempt.session_id == uuid.UUID(sid))).scalar_one(), 1)
            with self.assertRaises(HTTPException) as ctx:  # the id of an old answer cannot be used for another turn
                engine.submit(db, user, sid, pos + 2, request_id, text="x" * 3)
            self.assertEqual(ctx.exception.detail, "REQUEST_ID_REUSED")
            with self.assertRaises(HTTPException) as ctx:
                engine.submit(db, user, sid, pos, "short", text="Hallo")
            self.assertEqual(ctx.exception.detail, "REQUEST_ID_INVALID")

    def test_only_the_current_turn_can_be_answered_and_a_finished_session_is_closed(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            sid = view["session"]["id"]
            for wrong in (1, 3, 4, 99):
                with self.assertRaises(HTTPException) as ctx:
                    engine.submit(db, user, sid, wrong, rid(), text="Hallo")
                self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (409, "NOT_CURRENT_TURN"))
            engine.abandon(db, user, sid)
            with self.assertRaises(HTTPException) as ctx:
                engine.submit(db, user, sid, 2, rid(), text="Hallo")
            self.assertEqual(ctx.exception.detail, "SESSION_NOT_ACTIVE")

    def test_session_recovery_resumes_the_same_position_and_restart_begins_again(self):
        from sqlalchemy import select

        from app.models.dialog import DialogSession
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            sid = view["session"]["id"]
            out = self.say(db, user, view, "Hallo VIZU-Bot, wie geht's?")
            with self.Session() as other:  # a new browser / device: a fresh database session and a fresh start call
                again = engine.start(other, user, topic["slug"])
                self.assertEqual(again["session"]["id"], sid)
                self.assertEqual(again["student_turn"]["position"], out["next"]["student_turn"]["position"])
                self.assertEqual([b["position"] for b in again["pending_bot"]], [3], "the bot line that leads to the open question is replayed")
                self.assertEqual(again["session"]["progress"]["turns_done"], 1)
                fresh = engine.start(other, user, topic["slug"], restart=True)
                self.assertNotEqual(fresh["session"]["id"], sid)
                self.assertEqual(fresh["session"]["progress"]["turns_done"], 0)
            self.assertEqual(db.execute(select(DialogSession.status).where(DialogSession.id == uuid.UUID(sid))).scalar_one(), "abandoned")

    def test_typed_fallback_is_accepted_but_pronunciation_is_not_claimed(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            sid = view["session"]["id"]
            out = engine.submit(db, user, sid, view["student_turn"]["position"], rid(), text="Hallo VIZU-Bot, wie geht's?")
            self.assertEqual((out["accepted"], out["input_mode"], out["feedback"]["pronunciation_scored"], out["feedback"]["pronunciation"], out["feedback"]["basis"]), (True, "text", False, None, "text_only"))
            self.assertEqual(engine.get(db, user, sid)["session"]["progress"]["turns_done"], 1)
            with self.assertRaises(HTTPException) as ctx:
                engine.submit(db, user, sid, out["next"]["student_turn"]["position"], rid(), text="   ")
            self.assertEqual(ctx.exception.detail, "TEXT_REQUIRED")

    def test_typed_turns_cap_the_score_and_show_up_in_the_report(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db, 4)
            view = {"session": view["session"], "student_turn": view["student_turn"]}
            while True:
                out = engine.submit(db, user, view["session"]["id"], view["student_turn"]["position"], rid(), text=self.perfect(topic, view["student_turn"]))
                if out["completed"]:
                    break
                view["student_turn"] = out["next"]["student_turn"]
            self.assertEqual((out["score"], out["report"]["typed"]), (70, out["report"]["turns_total"]))
            self.assertTrue(any("getippt" in r for r in out["report"]["recommendations"]["de"]))

    def test_daily_attempt_limit(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            sid = view["session"]["id"]
            with mock.patch.object(settings_store, "get_all", return_value={**config.DEFAULTS, "daily_attempt_limit": 1}):
                engine.submit(db, user, sid, view["student_turn"]["position"], rid(), text="Das Wetter ist schön heute")
                with self.assertRaises(HTTPException) as ctx:
                    engine.submit(db, user, sid, view["student_turn"]["position"], rid(), text="Das Wetter ist schön heute")
            self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (429, "DAILY_LIMIT_REACHED"))

    def test_answer_rate_limit(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic, view = self.start(db)
            with mock.patch.dict(config.THROTTLE, {"answer": (2, 60.0)}):
                for _ in range(2):
                    engine.submit(db, user, view["session"]["id"], view["student_turn"]["position"], rid(), text="Das Wetter ist schön heute")
                with self.assertRaises(HTTPException) as ctx:
                    engine.submit(db, user, view["session"]["id"], view["student_turn"]["position"], rid(), text="Das Wetter ist schön heute")
            self.assertEqual(ctx.exception.status_code, 429)


class TestPrivacyAndAccess(DialogDbCase):
    def test_other_students_sessions_look_like_missing_ones(self):
        from app.services.dialog import engine

        with self.Session() as db:
            owner, intruder, topic = self.user(db), self.user(db), self.topic(db)
            view = engine.start(db, owner, topic["slug"])
            sid = view["session"]["id"]
            for call in (lambda: engine.get(db, intruder, sid), lambda: engine.abandon(db, intruder, sid), lambda: engine.submit(db, intruder, sid, 2, rid(), text="Hallo"),
                         lambda: engine.audio_text(db, intruder, sid, "turn-1"), lambda: engine.get(db, owner, "not-a-uuid")):
                with self.assertRaises(HTTPException) as ctx:
                    call()
                self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (404, "SESSION_NOT_FOUND"))
            self.assertEqual(engine.get(db, owner, sid)["session"]["status"], "active", "the intruder's abandon did nothing")

    def test_unpublished_topics_cannot_be_started_and_are_not_listed(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, draft = self.user(db), self.topic(db, publish=False)
            with self.assertRaises(HTTPException) as ctx:
                engine.start(db, user, draft["slug"])
            self.assertEqual(ctx.exception.status_code, 404)
            self.assertNotIn(draft["slug"], [t["slug"] for t in engine.list_topics(db, user)])

    def test_the_bot_only_speaks_text_chosen_by_the_server(self):
        from app.services.dialog import engine

        with self.Session() as db:
            user, topic = self.user(db), self.topic(db)
            sid = engine.start(db, user, topic["slug"])["session"]["id"]
            self.assertEqual(engine.audio_text(db, user, sid, "turn-1"), "Hallo! Ich bin VIZU-Bot. Schön, dich zu sehen!")
            self.assertEqual(engine.audio_text(db, user, sid, "turn-2"), "Hallo, VIZU-Bot! Wie geht's?")  # a repeat turn: the bot says the target
            self.assertEqual(engine.audio_text(db, user, sid, "target-4"), "Ich heiße Anna.")  # the model answer, only via target-N
            self.assertEqual(engine.audio_text(db, user, sid, "phrase-retry"), "Bitte wiederhole den Satz.")
            for bad in ("turn-4", "target-1", "target-999", "phrase-evil", "turn-x", "../../etc/passwd", "text-Hallo", "phrase-"):
                with self.assertRaises(HTTPException, msg=bad) as ctx:
                    engine.audio_text(db, user, sid, bad)
                self.assertEqual(ctx.exception.detail, "AUDIO_NOT_FOUND")

    def test_tts_is_cached_falls_back_to_the_browser_and_reports_failures(self):
        from app.services.dialog import engine

        mp3 = b"\xff\xfb" + b"\x00" * 900
        with self.Session() as db:
            user, topic = self.user(db), self.topic(db)
            sid = engine.start(db, user, topic["slug"])["session"]["id"]
            with self.assertRaises(HTTPException) as ctx:  # no TTS key at all: the client uses the browser voice
                engine.audio_file(db, user, sid, "turn-1")
            self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (503, "TTS_UNAVAILABLE"))
            with mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"), mock.patch.object(providers, "http_post", return_value=mp3) as post:
                path, mime = engine.audio_file(db, user, sid, "turn-1")
                again, _ = engine.audio_file(db, user, sid, "turn-1")
                self.assertEqual((mime, path, post.call_count), ("audio/mpeg", again, 1), "a static line is synthesised once and then cached")
                self.assertEqual(path.read_bytes(), mp3)
                engine.audio_file(db, user, sid, "phrase-good")
                self.assertEqual(post.call_count, 2)
            with mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"), mock.patch.object(providers, "http_post", side_effect=providers.ProviderError("HTTP 500")):
                with self.assertRaises(HTTPException) as ctx:
                    engine.audio_file(db, user, sid, "phrase-listen")
                self.assertEqual(ctx.exception.detail, "TTS_UNAVAILABLE")
            self.assertEqual(engine.get(db, user, sid)["voice"]["server_audio"], False)
            with mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"):
                self.assertEqual(engine.get(db, user, sid)["voice"], {"server_audio": True, "provider": "openai", "slow": True})

    def test_personalised_lines_are_synthesised_per_text_not_shared(self):
        from app.services.dialog import engine

        with self.Session() as db:
            a, b, topic = self.user(db), self.user(db), self.topic(db)
            sa, sb = engine.start(db, a, topic["slug"])["session"]["id"], engine.start(db, b, topic["slug"])["session"]["id"]
            for sid, user, name in ((sa, a, "Anna"), (sb, b, "Jasur")):
                with self.stt("Hallo VIZU-Bot, wie geht's?"):
                    engine.submit(db, user, sid, 2, rid(), upload=(WAV, "audio/wav"))
                with self.stt(f"Ich heiße {name}"):
                    engine.submit(db, user, sid, 4, rid(), upload=(WAV, "audio/wav"))
            self.assertIn("Anna", engine.audio_text(db, a, sa, "turn-5"))
            self.assertIn("Jasur", engine.audio_text(db, b, sb, "turn-5"))
            self.assertNotIn("Jasur", engine.audio_text(db, a, sa, "turn-5"))


class TestPronunciationProviderInTheEngine(DialogDbCase):
    def test_azure_scores_are_stored_reported_and_can_force_a_retry(self):
        from sqlalchemy import select

        from app.models.dialog import DialogPronunciationAssessment
        from app.services.dialog import engine
        from app.services.dialog.pronunciation import ProviderPron

        weak = ProviderPron("azure", 40, 55, 100, 50, True, [{"word": "hallo", "accuracy": 40, "phonemes": [{"phoneme": "h", "accuracy": 20}]}])
        strong = ProviderPron("azure", 91, 85, 100, 80, True, [])
        with self.Session() as db:
            user, topic = self.user(db), self.topic(db, 4)
            view = engine.start(db, user, topic["slug"])
            with self.stt("Hallo"), mock.patch.object(providers, "assess_pronunciation", return_value=weak):
                pass
            repeat = next(t for t in topic["turns"] if t["kind"] == "repeat")
            # first student turn of "Mein Tagesablauf" is an answer; drive it, then the repeat
            while view["student_turn"]["kind"] != "repeat":
                out = self.say(db, user, view, self.perfect(topic, view["student_turn"]))
                view = {"session": view["session"], "student_turn": out["next"]["student_turn"]}
            with mock.patch.object(providers, "assess_pronunciation", return_value=weak):
                bad = self.say(db, user, view, repeat["text_de"])
            self.assertEqual((bad["outcome"], bad["feedback"]["pronunciation"], bad["feedback"]["basis"], bad["feedback"]["phoneme_level"]), (config.RETRY_PRONUNCIATION, 40, "provider", True))
            self.assertTrue(any(i["code"] == "phoneme" for i in bad["feedback"]["issues"]))
            with mock.patch.object(providers, "assess_pronunciation", return_value=strong):
                good = self.say(db, user, view, repeat["text_de"])
            self.assertTrue(good["accepted"])
            rows = db.execute(select(DialogPronunciationAssessment)).scalars().all()
            self.assertTrue(any(r.accuracy == 91 and r.phoneme_level and r.basis == "provider" for r in rows))
            while not good["completed"]:
                good = self.say(db, user, {"session": view["session"], "student_turn": good["next"]["student_turn"]}, self.perfect(topic, good["next"]["student_turn"]))
            self.assertEqual(good["report"]["pronunciation"]["provider_avg"], 91)
            self.assertTrue(good["report"]["common_mistakes"] == [] or all("code" in m for m in good["report"]["common_mistakes"]))
            self.assertGreaterEqual(good["report"]["retries"], 1)


class TestAdmin(DialogDbCase):
    def test_publish_needs_a_complete_script_and_turn_edits_are_validated(self):
        from app.models.dialog import DialogTopic
        from app.services.dialog import admin

        with self.Session() as db:
            actor = self.user(db, "ADMIN")
            slug = f"admin-{self.tag}-{uuid.uuid4().hex[:4]}"
            self.slugs.append(slug)
            created = admin.create_topic(db, actor, {"slug": slug, "level": "A2", "title_de": "Neu", "title_uz": "Yangi", "scene_key": "cafe"})
            self.assertEqual((created["status"], created["student_turns"]), ("draft", 0))
            with self.assertRaises(HTTPException) as ctx:
                admin.set_status(db, actor, created["id"], "published")
            self.assertIn("NO_STUDENT_TURN", ctx.exception.detail)
            bot = {"position": 1, "speaker": "bot", "kind": "say", "text_de": "Hallo!", "text_uz": "Salom!"}
            admin.save_turn(db, actor, created["id"], bot)
            with self.assertRaises(HTTPException) as ctx:
                admin.save_turn(db, actor, created["id"], {**bot, "text_uz": "Привет"})
            self.assertTrue(ctx.exception.detail.startswith("TURN_UZBEK_LATIN"))
            with self.assertRaises(HTTPException) as ctx:
                admin.save_turn(db, actor, created["id"], {**bot, "position": 1})
            self.assertEqual(ctx.exception.detail, "POSITION_TAKEN")
            with self.assertRaises(HTTPException) as ctx:
                admin.save_turn(db, actor, created["id"], {"position": 2, "speaker": "student", "kind": "say", "text_de": "x", "text_uz": "y"})
            self.assertTrue(ctx.exception.detail.startswith("TURN_KIND_INVALID"))
            answer = {"position": 2, "speaker": "student", "kind": "answer", "text_de": "Ich heiße Anna.", "text_uz": "Ismingizni ayting.", "accepted": ["Ich heiße {name}"], "intent": "name", "slot": "name"}
            full = admin.save_turn(db, actor, created["id"], answer)
            self.assertEqual(full["turn_list"][1]["intent"], "NAME")
            with self.assertRaises(HTTPException) as ctx:  # an answer turn needs a hint before it may go live
                admin.set_status(db, actor, created["id"], "published")
            self.assertIn("HINT_MISSING_AT_2", ctx.exception.detail)
            turn_id = full["turn_list"][1]["id"]
            admin.save_turn(db, actor, created["id"], {**answer, "hint_de": "Sag: Ich heiße ...", "hint_uz": "Ayting: Ich heiße ..."}, turn_id=uuid.UUID(turn_id))
            self.assertEqual(admin.set_status(db, actor, created["id"], "published")["status"], "published")
            self.assertEqual(db.get(DialogTopic, uuid.UUID(created["id"])).status, "published")
            with self.assertRaises(HTTPException) as ctx:
                admin.save_turn(db, actor, created["id"], {**answer, "accepted": ["Ich ({name}"]}, turn_id=uuid.UUID(turn_id))
            self.assertTrue(ctx.exception.status_code in (422, 500) and "TEMPLATE" in ctx.exception.detail or ctx.exception.status_code == 422)
            with self.assertRaises(HTTPException) as ctx:
                admin.update_topic(db, actor, created["id"], {"slug": "other"})
            self.assertTrue(ctx.exception.detail.startswith("SLUG_LOCKED"))
            with self.assertRaises(HTTPException) as ctx:
                admin.update_topic(db, actor, created["id"], {"scene_key": "moon"})
            self.assertEqual(ctx.exception.detail, "SCENE_UNKNOWN")
            self.assertEqual(admin.update_topic(db, actor, created["id"], {"title_uz": "Yangi mavzu", "estimated_minutes": 9})["title_uz"], "Yangi mavzu")

    def test_turns_with_learner_history_cannot_be_deleted_or_change_kind(self):
        from app.services.dialog import admin, engine

        with self.Session() as db:
            actor, student, topic = self.user(db, "ADMIN"), self.user(db), self.topic(db)
            from app.models.dialog import DialogTopic
            from sqlalchemy import select

            row = db.execute(select(DialogTopic).where(DialogTopic.slug == topic["slug"])).scalar_one()
            view = engine.start(db, student, topic["slug"])
            detail = admin.get_topic(db, row.id)
            current = next(t for t in detail["turn_list"] if t["position"] == view["student_turn"]["position"])
            with self.assertRaises(HTTPException) as ctx:
                admin.delete_turn(db, actor, row.id, uuid.UUID(current["id"]))
            self.assertEqual(ctx.exception.detail.split(":")[0], "TURN_IN_USE")
            self.say(db, student, view, "Hallo VIZU-Bot, wie geht's?")
            with self.assertRaises(HTTPException) as ctx:
                admin.delete_turn(db, actor, row.id, uuid.UUID(current["id"]))
            self.assertEqual(ctx.exception.detail.split(":")[0], "TURN_HAS_HISTORY")
            with self.assertRaises(HTTPException) as ctx:
                admin.save_turn(db, actor, row.id, {**{k: current[k] for k in ("position", "speaker", "text_de", "text_uz")}, "kind": "answer", "accepted": ["{*}"]}, turn_id=uuid.UUID(current["id"]))
            self.assertEqual(ctx.exception.detail.split(":")[0], "TURN_HAS_HISTORY")

    def test_statistics_are_anonymous_and_providers_never_expose_keys(self):
        import json

        from app.services.dialog import admin, engine

        with self.Session() as db:
            student, topic = self.user(db), self.topic(db)
            view = engine.start(db, student, topic["slug"])
            self.say(db, student, view, "Hallo VIZU-Bot, wie geht's?")
            blob = json.dumps(admin.stats(db), ensure_ascii=False, default=str)
            for private in (str(student.id), student.email, student.username, "Hallo VIZU-Bot"):
                self.assertNotIn(private, blob)
            mine = next(t for t in admin.stats(db)["topics"] if t["slug"] == topic["slug"])
            self.assertEqual((mine["started"], mine["active"], mine["completed"]), (1, 1, 0))
            with mock.patch.object(providers.settings, "AZURE_SPEECH_KEY", "azure-secret-123"), mock.patch.object(providers.settings, "AZURE_SPEECH_REGION", "secret-region"), \
                    mock.patch.object(providers.settings, "GEMINI_API_KEY", "gemini-secret-456"):
                status = json.dumps(admin.providers_status(db))
            for secret in ("azure-secret-123", "secret-region", "gemini-secret-456"):
                self.assertNotIn(secret, status)
            self.assertIn("phoneme_level", status)

    def test_settings_are_validated_and_audited(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        with self.Session() as db:
            actor = self.user(db, "SUPER_ADMIN")
            out = settings_store.update(db, actor, {"max_retries": 2, "tts_speed": "normal", "accept_accuracy": 80})
            self.assertEqual({s["key"]: s["value"] for s in out}["max_retries"], 2)
            self.assertEqual(settings_store.get_all(db)["accept_accuracy"], 80)
            for bad in ({"max_retries": 0}, {"max_retries": True}, {"tts_provider": "elevenlabs"}, {"nope": 1}, {"accept_accuracy": 500}):
                with self.assertRaises(HTTPException) as ctx:
                    settings_store.update(db, actor, bad)
                self.assertEqual(ctx.exception.status_code, 422)
            self.assertEqual(settings_store.get_all(db)["max_retries"], 2, "a rejected change writes nothing")
            self.assertTrue(db.execute(select(AuditLog).where(AuditLog.actor_id == str(actor.id), AuditLog.action == "dialog_settings_update")).first())


class TestApiGuards(DialogDbCase):
    def client(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.main import app

        return TestClient(app)

    def headers(self, user):
        from app.core.security.jwt import create_user_token

        return {"Authorization": f"Bearer {create_user_token(user)}"}

    def test_every_route_needs_a_login(self):
        client = self.client()
        sid, tid = uuid.uuid4(), uuid.uuid4()
        gets = ["/dialog/topics", f"/dialog/sessions/{sid}", f"/dialog/sessions/{sid}/audio/turn-1", "/admin/dialog/topics", f"/admin/dialog/topics/{tid}", "/admin/dialog/providers", "/admin/dialog/stats", "/admin/dialog/settings"]
        posts = [("/dialog/topics/sich-vorstellen/start", None), (f"/dialog/sessions/{sid}/text", {"position": 2, "request_id": "a" * 12, "text": "Hallo"}), (f"/dialog/sessions/{sid}/abandon", None),
                 ("/admin/dialog/topics", {"slug": "abc"}), (f"/admin/dialog/topics/{tid}/status", {"status": "published"}), (f"/admin/dialog/topics/{tid}/turns", {})]
        for prefix in ("", "/api/v1"):
            for path in gets:
                with self.subTest(path=prefix + path):
                    self.assertEqual(client.get(prefix + path).status_code, 401)
            for path, body in posts:
                with self.subTest(path=prefix + path):
                    self.assertEqual(client.post(prefix + path, json=body).status_code, 401)
            self.assertEqual(client.post(f"{prefix}/dialog/sessions/{sid}/answer", files={"audio": ("a.wav", WAV, "audio/wav")}, data={"position": 2, "request_id": "a" * 12}).status_code, 401)
        self.assertEqual(client.put("/api/v1/admin/dialog/settings", json={"values": {}}).status_code, 401)
        self.assertEqual(client.patch(f"/api/v1/admin/dialog/topics/{tid}", json={"title_de": "x"}).status_code, 401)
        self.assertEqual(client.put(f"/api/v1/admin/dialog/topics/{tid}/turns/{tid}", json={}).status_code, 401)
        self.assertEqual(client.delete(f"/api/v1/admin/dialog/topics/{tid}/turns/{tid}").status_code, 401)

    def test_students_cannot_use_admin_routes_and_staff_roles_are_separated(self):
        client = self.client()
        with self.Session() as db:
            student, content, support, root = self.user(db), self.user(db, "CONTENT_MANAGER"), self.user(db, "SUPPORT"), self.user(db, "SUPER_ADMIN")
        tid = uuid.uuid4()
        for path in ("/admin/dialog/topics", "/admin/dialog/stats", "/admin/dialog/providers", "/admin/dialog/settings"):
            self.assertEqual(client.get("/api/v1" + path, headers=self.headers(student)).status_code, 403, path)
        for method, path, body in (("post", "/admin/dialog/topics", {"slug": "abc", "title_de": "a", "title_uz": "b"}), ("post", f"/admin/dialog/topics/{tid}/status", {"status": "draft"}),
                                   ("patch", f"/admin/dialog/topics/{tid}", {"title_de": "x"}), ("put", "/admin/dialog/settings", {"values": {}})):
            self.assertEqual(getattr(client, method)("/api/v1" + path, json=body, headers=self.headers(student)).status_code, 403, path)
        self.assertEqual(client.get("/api/v1/admin/dialog/topics", headers=self.headers(support)).status_code, 200, "support may read")
        self.assertEqual(client.post(f"/api/v1/admin/dialog/topics/{tid}/status", json={"status": "draft"}, headers=self.headers(support)).status_code, 403, "support may not edit content")
        self.assertEqual(client.put("/api/v1/admin/dialog/settings", json={"values": {"max_retries": 2}}, headers=self.headers(content)).status_code, 403, "only a super admin changes providers / thresholds")
        self.assertEqual(client.put("/api/v1/admin/dialog/settings", json={"values": {"max_retries": 2}}, headers=self.headers(root)).status_code, 200)
        self.assertEqual(client.post(f"/api/v1/admin/dialog/topics/{tid}/status", json={"status": "draft"}, headers=self.headers(content)).status_code, 404, "allowed role, unknown topic")

    def test_student_round_trip_over_http_and_forbidden_body_fields(self):
        client = self.client()
        with self.Session() as db:
            student, topic = self.user(db), self.topic(db)
        h = self.headers(student)
        listing = client.get("/api/v1/dialog/topics", headers=h).json()
        self.assertIn(topic["slug"], [t["slug"] for t in listing["topics"]])
        view = client.post(f"/api/v1/dialog/topics/{topic['slug']}/start", json={}, headers=h).json()
        sid, pos = view["session"]["id"], view["student_turn"]["position"]
        for forbidden in ({"score": 100}, {"completed": True}, {"outcome": "ACCEPT"}, {"user_id": "x"}):
            res = client.post(f"/api/v1/dialog/sessions/{sid}/text", json={"position": pos, "request_id": rid(), "text": "Hallo", **forbidden}, headers=h)
            self.assertEqual(res.status_code, 422, forbidden)
        with self.stt("Hallo VIZU-Bot, wie geht's?"):
            res = client.post(f"/api/v1/dialog/sessions/{sid}/answer", files={"audio": ("a.wav", WAV, "audio/wav")}, data={"position": pos, "request_id": rid(), "duration_ms": 1500}, headers=h)
        self.assertEqual((res.status_code, res.json()["accepted"]), (200, True))
        res = client.post(f"/api/v1/dialog/sessions/{sid}/answer", files={"audio": ("a.wav", b"nonsense" * 300, "audio/wav")}, data={"position": pos + 2, "request_id": rid()}, headers=h)
        self.assertEqual((res.status_code, res.json()["message"]), (415, "AUDIO_FORMAT_UNSUPPORTED"))
        other = self.headers(self.user_for_http())
        self.assertEqual(client.get(f"/api/v1/dialog/sessions/{sid}", headers=other).status_code, 404)
        self.assertEqual(client.get(f"/api/v1/dialog/sessions/{sid}/audio/turn-1", headers=other).status_code, 404)
        audio_res = client.get(f"/api/v1/dialog/sessions/{sid}/audio/turn-1", headers=h)
        self.assertEqual((audio_res.status_code, audio_res.json()["message"]), (503, "TTS_UNAVAILABLE"))
        with mock.patch.object(providers.settings, "OPENAI_API_KEY", "o"), mock.patch.object(providers, "http_post", return_value=b"\xff\xfb" + b"\x00" * 900):
            audio_res = client.get(f"/api/v1/dialog/sessions/{sid}/audio/turn-1", headers=h)
        self.assertEqual((audio_res.status_code, audio_res.headers["content-type"], audio_res.headers["cache-control"]), (200, "audio/mpeg", "private, no-store"))

    def user_for_http(self):
        with self.Session() as db:
            return self.user(db)


if __name__ == "__main__":
    unittest.main()
