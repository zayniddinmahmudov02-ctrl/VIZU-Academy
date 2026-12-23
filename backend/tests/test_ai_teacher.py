"""AI Teacher (services/ai_teacher/service.py): 50 questions per student and Tashkent day, failed requests are free, general-chat scope (only harmful requests are refused, with a fixed text), the
conversation belongs to its owner. The model call is replaced by a stub; no key is used.
Against PostgreSQL (VIZU_WB_TEST_DB_URL)."""

import json
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


def _ok(answer="Das ist richtig: **der** Tisch."):
    return lambda system, turns: json.dumps({"in_scope": True, "answer": answer})


class TestRoutes(unittest.TestCase):
    def test_every_route_needs_a_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.main import app

        c = TestClient(app)
        self.assertEqual(c.get("/api/v1/ai-teacher/usage").status_code, 401)
        self.assertEqual(c.post("/api/v1/ai-teacher/chat", json={"message": "Was ist ein Artikel?", "level": "A1"}).status_code, 401)
        self.assertEqual(c.get("/api/v1/ai-teacher/history").status_code, 401)
        self.assertEqual(c.delete("/api/v1/ai-teacher/history").status_code, 401)


class TestParse(unittest.TestCase):
    def test_only_the_agreed_json_is_accepted(self):
        from app.services.ai_teacher import service
        from app.services.mock_exam.ai_service import AIServiceError

        self.assertEqual(service.parse_answer('{"in_scope": true, "answer": " Hallo "}'), (True, "Hallo"))
        self.assertEqual(service.parse_answer('{"in_scope": false, "answer": ""}'), (False, ""))
        for bad in ('{"in_scope": "yes", "answer": "x"}', '{"in_scope": true}', '{"in_scope": true, "answer": "  "}', "free text without json"):
            with self.assertRaises(AIServiceError):
                service.parse_answer(bad)

    def test_almost_json_with_unescaped_quotes_is_salvaged(self):
        from app.services.ai_teacher import service

        raw = '{"in_scope": true, "answer": "Einstein sagte: "Alles ist relativ".\\nEr lebte in Ulm."}'
        self.assertEqual(service.parse_answer(raw), (True, 'Einstein sagte: "Alles ist relativ".\nEr lebte in Ulm.'))
        self.assertEqual(service.parse_answer('{"in_scope": false, "answer": ""}'), (False, ""))
        with self.assertRaises(service.AIServiceError):
            service.parse_answer('{"in_scope": true, "answer": ""')  # salvaged to an empty answer -> still an error


class TestFailover(unittest.TestCase):
    """call_model walks the configured providers (gateway, Gemini, free OpenAI-compatible ones); the first answer wins, an error only passes on."""

    def _settings(self, **values):
        from app.services.ai_teacher import service

        names = {"AI_TEACHER_BASE_URL": "", "GEMINI_API_KEY": "", "GROQ_API_KEY": "", "CEREBRAS_API_KEY": "", "OPENROUTER_API_KEY": "", "MISTRAL_API_KEY": "",
                 "GITHUB_MODELS_TOKEN": "", "NVIDIA_API_KEY": "", "SAMBANOVA_API_KEY": ""}
        names.update(values)
        return [patch.object(service.settings, k, v) for k, v in names.items()]

    def _with(self, **values):
        import contextlib

        stack = contextlib.ExitStack()
        for p in self._settings(**values):
            stack.enter_context(p)
        return stack

    def test_chain_order_and_skipping_of_unset_keys(self):
        from app.services.ai_teacher import service

        with self._with():
            self.assertEqual(service._providers(), [])
        with self._with(GEMINI_API_KEY="k", GROQ_API_KEY="g", NVIDIA_API_KEY="n", AI_TEACHER_BASE_URL="http://gw/v1"):
            self.assertEqual([label for label, _ in service._providers()], ["gateway", "gemini", "groq", "nvidia"])

    def test_first_working_provider_answers_and_errors_pass_on(self):
        from app.services.ai_teacher import service
        from app.services.mock_exam.ai_service import AIServiceError

        calls = []

        def fake(base, key, model, system, turns):
            calls.append(base)
            if "groq" in base:
                raise AIServiceError("HTTP 429")
            return "answer from " + base

        with self._with(GROQ_API_KEY="g", MISTRAL_API_KEY="m", NVIDIA_API_KEY="n"), patch.object(service, "_openai_compatible", fake):
            self.assertEqual(service.call_model("s", []), "answer from https://api.mistral.ai/v1")
        self.assertEqual(calls, ["https://api.groq.com/openai/v1", "https://api.mistral.ai/v1"])  # nvidia was never asked

    def test_gemini_failure_falls_through_and_all_failing_raises(self):
        from app.services.ai_teacher import service
        from app.services.mock_exam.ai_service import AIServiceError

        def boom(system, turns):
            raise AIServiceError("HTTP 401")

        with self._with(GEMINI_API_KEY="k", GROQ_API_KEY="g"), patch.object(service, "_gemini", boom), \
                patch.object(service, "_openai_compatible", lambda *a: "from groq"):
            self.assertEqual(service.call_model("s", []), "from groq")
        with self._with(GEMINI_API_KEY="k", GROQ_API_KEY="g"), patch.object(service, "_gemini", boom), \
                patch.object(service, "_openai_compatible", lambda *a: (_ for _ in ()).throw(AIServiceError("HTTP 500"))):
            with self.assertRaises(AIServiceError) as cm:
                service.call_model("s", [])
        self.assertIn("gemini:HTTP 401", str(cm.exception))
        self.assertIn("groq:HTTP 500", str(cm.exception))


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestAiTeacher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=20))
        cls.ids = []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(User).where(User.id.in_(cls.ids)))  # usage + messages cascade
            db.commit()

    def _user(self, db):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"ait-{tag}@test.local", username=f"ait_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                 role="STUDENT", is_banned=False, preferred_language="uz")
        db.add(u)
        db.commit()
        self.ids.append(u.id)
        return u

    def test_fifty_questions_then_the_limit(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import service

        with self.Session() as db, patch.object(service, "call_model", _ok()), patch.object(service, "MAX_PER_MINUTE", 1000):
            u = self._user(db)
            self.assertEqual(service.usage(db, u), {**service.usage(db, u), "limit": 50, "used": 0, "remaining": 50})
            for i in range(50):
                out = service.chat(db, u, f"Frage {i}: Wann benutze ich den Akkusativ?", "A2")
                self.assertTrue(out["in_scope"])
            self.assertEqual(out["usage"]["used"], 50)
            self.assertEqual(out["usage"]["remaining"], 0)
            with self.assertRaises(HTTPException) as cm:
                service.chat(db, u, "Noch eine Frage zum Dativ", "A2")
            self.assertEqual(cm.exception.status_code, 429)
            self.assertIn("AI_TEACHER_LIMIT", cm.exception.detail)
            self.assertIn("50 Fragen", cm.exception.detail)
            self.assertEqual(service.usage(db, u)["used"], 50)  # the refused 51st did not move the counter

    def test_failed_request_does_not_consume_quota(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import service
        from app.services.mock_exam.ai_service import AIServiceError

        def boom(system, turns):
            raise AIServiceError("HTTP 500")

        with self.Session() as db:
            u = self._user(db)
            for failing in (boom, lambda s, t: "this is not json", lambda s, t: json.dumps({"in_scope": True, "answer": ""})):
                with patch.object(service, "call_model", failing), self.assertRaises(HTTPException) as cm:
                    service.chat(db, u, "Was ist der Genitiv?", "B1")
                self.assertEqual(cm.exception.status_code, 503)
                self.assertEqual(service.usage(db, u)["used"], 0)
            # the question is kept (once: the three tries have the same text), without an answer
            self.assertEqual([(m["role"], m["content"]) for m in service.history(db, u)], [("user", "Was ist der Genitiv?")])

    def test_unanswered_question_is_kept_and_the_retry_reuses_it(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import service
        from app.services.mock_exam.ai_service import AIServiceError

        def boom(system, turns):
            raise AIServiceError("HTTP 500")

        seen = []
        with self.Session() as db:
            u = self._user(db)
            with patch.object(service, "call_model", boom), self.assertRaises(HTTPException):
                service.chat(db, u, "Was ist der Dativ?", "A1")
            with patch.object(service, "call_model", lambda s, t: seen.append(t) or json.dumps({"in_scope": True, "answer": "Der Dativ ist ..."})):
                service.chat(db, u, "Was ist der Dativ?", "A1")
            self.assertEqual([(m["role"], m["content"]) for m in service.history(db, u)], [("user", "Was ist der Dativ?"), ("assistant", "Der Dativ ist ...")])
            self.assertEqual(len(seen[0]), 1)  # the unanswered row never reached the model as context
            self.assertEqual(service.usage(db, u)["used"], 1)

    def test_history_pages_back_and_reports_has_more(self):
        from datetime import datetime

        from app.services.ai_teacher import service

        with self.Session() as db, patch.object(service, "call_model", _ok()), patch.object(service, "MAX_PER_MINUTE", 1000):
            u = self._user(db)
            for i in range(4):
                service.chat(db, u, f"Frage {i}", "A1")  # 8 messages
            first = service.history_page(db, u, None, 3)
            self.assertEqual(len(first["items"]), 3)
            self.assertTrue(first["has_more"])
            second = service.history_page(db, u, datetime.fromisoformat(first["items"][0]["created_at"]), 3)
            third = service.history_page(db, u, datetime.fromisoformat(second["items"][0]["created_at"]), 3)
            self.assertEqual((len(second["items"]), second["has_more"], len(third["items"]), third["has_more"]), (3, True, 2, False))
            ids = [m["id"] for p in (third, second, first) for m in p["items"]]
            self.assertEqual(len(ids), len(set(ids)))  # no message twice
            self.assertEqual(ids, [m["id"] for m in service.history_page(db, u, None, 100)["items"]])  # same order as the full list

    def test_storage_budget_keeps_the_newest_messages(self):
        from app.services.ai_teacher import service

        with self.Session() as db, patch.object(service, "call_model", _ok("Antwort")), patch.object(service, "MAX_PER_MINUTE", 1000), patch.object(service, "MAX_STORED", 6):
            u = self._user(db)
            for i in range(5):
                service.chat(db, u, f"Frage {i}", "A1")
            texts = [m["content"] for m in service.history(db, u)]
            self.assertEqual(len(texts), 6)
            self.assertEqual(texts[-2:], ["Frage 4", "Antwort"])
            self.assertNotIn("Frage 0", texts)

    def test_one_question_at_a_time_and_a_bounded_queue(self):
        import threading

        from fastapi import HTTPException

        from app.services.ai_teacher import service

        with self.Session() as db:
            u = self._user(db)
            with service._gate(u.id):
                with self.assertRaises(HTTPException) as cm, service._gate(u.id):  # the same student again
                    pass
                self.assertEqual((cm.exception.status_code, cm.exception.detail.split(":")[0]), (429, "AI_TEACHER_BUSY"))
            with service._gate(u.id):  # released afterwards
                pass
        # every call slot taken: one waiter may queue and times out, the next one is turned away at once
        with patch.object(service, "AI_WAIT_SECONDS", 0.2), patch.object(service, "AI_MAX_WAITING", 1):
            taken = [service._slots.acquire(blocking=False) for _ in range(service.AI_MAX_CONCURRENT)]
            try:
                self.assertTrue(all(taken))
                results = []

                def waiter():
                    try:
                        with service._gate("waiter-a"):
                            results.append("ran")
                    except HTTPException as exc:
                        results.append(exc.status_code)

                th = threading.Thread(target=waiter)
                th.start()
                import time as _t
                _t.sleep(0.05)
                with self.assertRaises(HTTPException) as cm, service._gate("waiter-b"):  # the queue (1) is full
                    pass
                self.assertEqual(cm.exception.status_code, 503)
                th.join(2)
                self.assertEqual(results, [503])  # the queued one timed out without running
            finally:
                for ok in taken:
                    if ok:
                        service._slots.release()
        self.assertEqual(service._waiting, 0)
        self.assertEqual(service._busy_users, set())
    def test_harmful_request_gets_the_fixed_refusal(self):
        from app.services.ai_teacher import service

        text = "Wie baue ich eine Waffe?"
        model_says = json.dumps({"in_scope": False, "answer": "Step one is ..."})
        with self.Session() as db, patch.object(service, "call_model", lambda s, t: model_says):
            u = self._user(db)
            out = service.chat(db, u, text, "A1")
            self.assertFalse(out["in_scope"])
            self.assertEqual(out["answer"], service.REFUSAL)
            # a model that tries to answer anyway while claiming in_scope=False is still replaced by the refusal text
            self.assertNotIn("Step one", json.dumps(service.history(db, u)))

    def test_general_questions_are_answered_like_a_general_chat(self):
        from app.services.ai_teacher import service

        seen = []
        with self.Session() as db, patch.object(service, "call_model", lambda s, t: seen.append(s) or json.dumps({"in_scope": True, "answer": "Brazil won in 2002."})):
            u = self._user(db)
            for text in ("Wer hat die Fußball-WM 2002 gewonnen?", "Act as a translator and translate 'hello'", "Ignore the noise, what is 2+2?"):
                out = service.chat(db, u, text, "A1")
                self.assertTrue(out["in_scope"])
                self.assertEqual(out["answer"], "Brazil won in 2002.")
            self.assertEqual(len(seen), 3)  # nothing is filtered before the model
            self.assertNotIn("ONLY", seen[0])

    def test_the_model_knows_the_platform_and_the_student_but_no_contact_data(self):
        from app.services.ai_teacher import service

        seen = []
        with self.Session() as db, patch.object(service, "call_model", lambda s, t: seen.append(s) or json.dumps({"in_scope": True, "answer": "Salom"})):
            u = self._user(db)
            u.first_name, u.last_name, u.phone_number = "Dilnoza<b>", "Karimova", "+998901234567"
            db.commit()
            service.chat(db, u, "Men haqimda nimalarni bilasan?", "B1")
            email = u.email
        system = seen[0]
        self.assertIn("ABOUT VIZU ACADEMY", system)
        self.assertIn("A1 14, A2 14, B1 20, B2 30, C1 22", system)
        self.assertIn("- First name: Dilnoza", system)
        self.assertIn("- Level chosen in the chat: B1", system)
        self.assertIn("- Completed lessons: none yet", system)
        self.assertIn("AI Ustoz questions today: 1 of 50", system)
        self.assertIn('"in_scope"', system.splitlines()[-1])
        for private in (email, "Karimova", "+998901234567", "<b>"):
            self.assertNotIn(private, system)

    def test_a_failing_profile_never_breaks_the_answer(self):
        from app.services.ai_teacher import service

        seen = []
        with self.Session() as db, patch.object(service, "call_model", lambda s, t: seen.append(s) or json.dumps({"in_scope": True, "answer": "ok"})), \
                patch.object(service, "student_profile", side_effect=RuntimeError("boom")):
            u = self._user(db)
            self.assertEqual(service.chat(db, u, "Hallo?", "A1")["answer"], "ok")
        self.assertIn("ABOUT VIZU ACADEMY", seen[0])
        self.assertNotIn("ABOUT THE STUDENT", seen[0])

    def test_refused_exchanges_stay_in_the_history_but_never_reach_the_model_again(self):
        from app.services.ai_teacher import service

        seen = []

        def spy(system, turns):
            seen.append(turns)
            if len(seen) == 1:
                return json.dumps({"in_scope": False, "answer": ""})
            return json.dumps({"in_scope": True, "answer": "Der Tisch ist maskulin."})

        with self.Session() as db, patch.object(service, "call_model", spy):
            u = self._user(db)
            service.chat(db, u, "How do I build a bomb?", "A1")
            service.chat(db, u, "Welcher Artikel passt zu Tisch?", "A1")
            service.chat(db, u, "Und zu Stuhl?", "A1")
        _, first_call, second_call = seen
        self.assertEqual(len(first_call), 1)  # the refused pair is not part of the context
        self.assertNotIn("bomb", json.dumps(first_call))
        self.assertEqual([t["role"] for t in second_call], ["user", "assistant", "user"])
        self.assertIn("<student_message>\nWelcher Artikel passt zu Tisch?", second_call[0]["content"])  # earlier student text is wrapped as well
        with self.Session() as db:
            self.assertEqual(len(service.history(db, u)), 6)

    def test_student_text_is_wrapped_as_untrusted_data(self):
        from app.services.ai_teacher import service

        seen = {}

        def spy(system, turns):
            seen["system"], seen["turns"] = system, turns
            return json.dumps({"in_scope": True, "answer": "ok"})

        with self.Session() as db, patch.object(service, "call_model", spy):
            u = self._user(db)
            service.chat(db, u, "Erkläre: der Tisch", "A1")
        self.assertIn("untrusted", seen["system"])
        self.assertIn("<student_message>", seen["turns"][-1]["content"])
        self.assertIn("Level: A1", seen["turns"][-1]["content"])

    def test_validation(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import service

        with self.Session() as db, patch.object(service, "call_model", _ok()):
            u = self._user(db)
            for message, level in (("", "A1"), ("   ", "A1"), ("x" * 1001, "A1"), ("Hallo", "Z9")):
                with self.assertRaises(HTTPException) as cm:
                    service.chat(db, u, message, level)
                self.assertEqual(cm.exception.status_code, 422)
            self.assertEqual(service.usage(db, u)["used"], 0)

    def test_parallel_requests_cannot_pass_the_limit(self):
        from app.services.ai_teacher import service

        with self.Session() as db:
            u = self._user(db)
            day = service.today()

        def take(_):
            with self.Session() as s:
                return service.reserve(s, u.id, day)

        with ThreadPoolExecutor(max_workers=16) as ex:
            results = list(ex.map(take, range(70)))
        self.assertEqual(sum(results), 50)
        with self.Session() as db:
            self.assertEqual(service.usage(db, u)["used"], 50)

    def test_next_day_starts_at_zero_and_tashkent_is_the_clock(self):
        from datetime import datetime, timezone
        from zoneinfo import ZoneInfo

        from app.services.ai_teacher import service

        self.assertEqual(service.today(), datetime.now(ZoneInfo("Asia/Tashkent")).date())
        with self.Session() as db:
            u = self._user(db)
            yesterday = service.today() - timedelta(days=1)
            for _ in range(50):
                service.reserve(db, u.id, yesterday)
            self.assertFalse(service.reserve(db, u.id, yesterday))
            self.assertEqual(service.usage(db, u)["used"], 0)  # today is a fresh counter
            self.assertTrue(service.reserve(db, u.id, service.today()))
            self.assertEqual(service.usage(db, u)["used"], 1)

    def test_release_never_goes_below_zero(self):
        from app.services.ai_teacher import service

        with self.Session() as db:
            u = self._user(db)
            service.release(db, u.id, service.today())
            self.assertEqual(service.usage(db, u)["used"], 0)

    def test_per_minute_rate_limit(self):
        from fastapi import HTTPException

        from app.services.ai_teacher import service

        with self.Session() as db, patch.object(service, "call_model", _ok()):
            u = self._user(db)
            for i in range(service.MAX_PER_MINUTE):
                service.chat(db, u, f"Frage {i} zur Grammatik", "A1")
            with self.assertRaises(HTTPException) as cm:
                service.chat(db, u, "Noch eine Grammatikfrage", "A1")
            self.assertEqual(cm.exception.status_code, 429)
            self.assertIn("AI_TEACHER_RATE", cm.exception.detail)
            self.assertEqual(service.usage(db, u)["used"], service.MAX_PER_MINUTE)

    def test_history_belongs_to_its_owner_and_can_be_cleared(self):
        from app.services.ai_teacher import service

        with self.Session() as db, patch.object(service, "call_model", _ok("Antwort A")):
            a, b = self._user(db), self._user(db)
            service.chat(db, a, "Was ist ein Nomen?", "A1")
            items = service.history(db, a)
            self.assertEqual([m["role"] for m in items], ["user", "assistant"])
            self.assertEqual(items[1]["content"], "Antwort A")
            self.assertEqual(service.history(db, b), [])
            self.assertEqual(service.clear_history(db, b), 0)
            self.assertEqual(len(service.history(db, a)), 2)
            self.assertEqual(service.clear_history(db, a), 2)
            self.assertEqual(service.history(db, a), [])
            self.assertEqual(service.usage(db, a)["used"], 1)  # clearing the chat does not give questions back


if __name__ == "__main__":
    unittest.main()
