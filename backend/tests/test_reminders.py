"""Daily study reminders: schedule, texts, Web Push encryption (RFC 8291 vector), and — with VIZU_WB_TEST_DB_URL
(DATABASE_NAME the same, migrated to head) — the API, the sending round and the journal."""

import json
import os
import unittest
import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from app.core.config import settings
from app.services.reminders import slots, texts, webpush

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
PASSWORD = "Student#12345"
TASHKENT = ZoneInfo("Asia/Tashkent")
ALL = set(slots.KINDS)
# a real browser key pair (RFC 8291, appendix A)
P256DH = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
AUTH = "BTBZMqHH6r4Tts7J_aSIgg"


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2027, 1, day, hour, minute, tzinfo=TASHKENT).astimezone(timezone.utc)


class TestSchedule(unittest.TestCase):
    def test_five_slots_a_day(self):
        self.assertEqual([(s.kind, s.default) for s in slots.SLOTS],
                         [("kurs", "08:00"), ("wortschatz", "12:00"), ("kurs", "16:00"), ("wortschatz", "19:00"), ("media", "21:00")])

    def test_due_only_inside_the_window_and_in_the_students_zone(self):
        def keys(now, tz="Asia/Tashkent", times=None, kinds=ALL, since=None):
            return [(s.key, d) for s, d in slots.due_slots(now, tz, times or {}, kinds, since)]

        self.assertEqual(keys(at(5, 7, 59)), [])
        self.assertEqual(keys(at(5, 8, 0)), [("kurs_1", date(2027, 1, 5))])
        self.assertEqual(keys(at(5, 8, 29)), [("kurs_1", date(2027, 1, 5))])
        self.assertEqual(keys(at(5, 8, 30)), [])
        self.assertEqual(keys(at(5, 8, 0), tz="Europe/Berlin"), [])  # 04:00 in Berlin
        self.assertEqual(keys(at(5, 12, 0), tz="Europe/Berlin"), [("kurs_1", date(2027, 1, 5))])
        self.assertEqual(keys(at(5, 8, 5), times={"kurs_1": "09:00"}), [])
        self.assertEqual(keys(at(5, 8, 5), kinds={"wortschatz", "media"}), [])
        self.assertEqual(keys(at(5, 8, 5), since=at(5, 8, 3)), [])  # switched on after the time: not sent afterwards
        self.assertEqual(keys(at(6, 0, 5), times={"media_1": "23:50"}), [("media_1", date(2027, 1, 5))])

    def test_broken_values_fall_back(self):
        self.assertEqual(slots.zone("Mars/Base").key, "Asia/Tashkent")
        self.assertFalse(slots.valid_zone("../../etc/passwd"))
        self.assertEqual(slots.slot_time(slots.SLOTS[0], {"kurs_1": "25:99"}), "08:00")


class TestTexts(unittest.TestCase):
    def test_at_least_seven_different_texts_per_kind(self):
        for kind in slots.KINDS:
            bodies = texts.load()[kind]["bodies"]
            self.assertGreaterEqual(len(bodies), 7, kind)
            self.assertEqual(len(set(bodies)), len(bodies), kind)

    def test_never_the_same_twice_in_a_row(self):
        last, seen = None, []
        for _ in range(30):
            last = texts.next_index("kurs", last, seed=12345)
            seen.append(texts.payload("kurs", last, "/x")["body"])
        self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])))
        self.assertEqual(len(set(seen)), len(texts.load()["kurs"]["bodies"]))

    def test_payload_has_the_pictures(self):
        message = texts.payload("media", 0, slots.URLS["media"])
        self.assertEqual(message["icon"], "/reminders/media.png")
        self.assertEqual(message["image"], "/reminders/media-big.png")
        self.assertEqual(message["badge"], "/reminders/badge.png")
        self.assertEqual(message["url"], "/erinnerung/media")


class TestWebPush(unittest.TestCase):
    def test_rfc8291_test_vector(self):
        body = webpush.encrypt(b"When I grow up, I want to be a watermelon", P256DH, AUTH,
                               sender_private="yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw", salt=webpush.b64decode("DGv6ra1nlYgDCS1FRnbzlw"))
        self.assertEqual(webpush.b64encode(body),
                         "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
                         "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")

    def test_vapid_header_is_signed_with_our_key(self):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

        public, private = webpush.generate_vapid_keys()
        header = webpush.vapid_authorization("https://fcm.googleapis.com/fcm/send/abc", public_key=public, private_key=private,
                                             subject="https://vizu-deutsch.com", now=1_800_000_000)
        token = header.split("t=")[1].split(",")[0]
        self.assertTrue(header.endswith(f"k={public}"))
        head, claims, signature = token.split(".")
        self.assertEqual(json.loads(webpush.b64decode(claims)),
                         {"aud": "https://fcm.googleapis.com", "exp": 1_800_043_200, "sub": "https://vizu-deutsch.com"})
        raw = webpush.b64decode(signature)
        key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), webpush.b64decode(public))
        key.verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")),
                   f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))

    def test_only_push_services_are_contacted(self):
        for good in ("https://fcm.googleapis.com/fcm/send/x", "https://jmt17.google.com/fcm/send/x",
                     "https://updates.push.services.mozilla.com/wpush/v2/x", "https://wns2-par02p.notify.windows.com/w/?token=x",
                     "https://web.push.apple.com/x"):
            self.assertTrue(webpush.endpoint_allowed(good), good)
        for bad in ("http://fcm.googleapis.com/fcm/send/x", "https://127.0.0.1/x", "https://localhost/x", "https://169.254.169.254/latest",
                    "https://fcm.googleapis.com.evil.example/x", "https://user@fcm.googleapis.com/x", "https://fcm.googleapis.com:8443/x",
                    "https://www.google.com/search", "https://evilpush.apple.com.example/x", "file:///etc/passwd", "https://[::1]/x", "x"):
            self.assertFalse(webpush.endpoint_allowed(bad), bad)
        self.assertEqual(webpush.send("https://127.0.0.1/x", P256DH, AUTH, {}, public_key="a", private_key="b", subject="c", ttl=1), 0)

    def test_subscription_keys_are_checked(self):
        self.assertTrue(webpush.keys_valid(P256DH, AUTH))
        self.assertFalse(webpush.keys_valid("B" + "A" * 86, AUTH))  # not a point of the curve
        self.assertFalse(webpush.keys_valid(P256DH, "AAAA"))


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL (+ DATABASE_NAME) to a migrated test database")
class TestReminderApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.security.password import hash_password
        from app.main import app
        from app.models.user import User

        cls.app, cls.client = app, TestClient(app)
        cls.engine = create_engine(DB_URL)
        cls.sess = sessionmaker(bind=cls.engine, expire_on_commit=False)()
        tag = cls.tag = uuid.uuid4().hex[:8]
        cls.users = []
        for name in ("a", "b"):
            user = User(email=f"rem-{name}-{tag}@test.local", username=f"rem_{name}_{tag}", password_hash=hash_password(PASSWORD),
                        is_active=True, is_verified=True, is_superuser=False, role="STUDENT", is_banned=False, preferred_language="uz",
                        first_name=name, last_name="Tester")
            cls.sess.add(user)
            cls.users.append(user)
        cls.sess.commit()
        cls.a, cls.b = cls.users
        public, private = webpush.generate_vapid_keys()
        cls.keys = patch.multiple(settings, VAPID_PUBLIC_KEY=public, VAPID_PRIVATE_KEY=private, REMINDERS_ENABLED=True)
        cls.keys.start()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.api.dependencies.auth import get_current_user
        from app.models.user import User

        cls.keys.stop()
        cls.app.dependency_overrides.pop(get_current_user, None)
        cls.sess.rollback()
        cls.sess.execute(delete(User).where(User.id.in_([u.id for u in cls.users])))
        cls.sess.commit()
        cls.sess.close()
        cls.engine.dispose()

    def setUp(self):
        from sqlalchemy import delete

        from app.models.reminder import PushSubscription, ReminderSend, ReminderSetting

        ids = [u.id for u in self.users]
        for model in (PushSubscription, ReminderSetting, ReminderSend):
            self.sess.execute(delete(model).where(model.user_id.in_(ids)))
        self.sess.commit()
        self.sent = []
        self.status = {}
        fake = patch("app.services.reminders.webpush.send", self._send)
        fake.start()
        self.addCleanup(fake.stop)
        self.as_(self.a)

    def _send(self, endpoint, p256dh, auth, message, **kwargs):
        self.sent.append((endpoint, message, kwargs.get("topic")))
        return self.status.get(endpoint, 201)

    def as_(self, user):
        from app.api.dependencies.auth import get_current_user

        if user is None:
            self.app.dependency_overrides.pop(get_current_user, None)
        else:
            self.app.dependency_overrides[get_current_user] = lambda: user

    def url(self, path: str = "") -> str:
        return f"/api/v1/reminders{path}"

    def endpoint(self, name: str) -> str:
        return f"https://fcm.googleapis.com/fcm/send/{self.tag}-{name}"

    def subscribe(self, name: str = "pc", *, user_action=True, agent="Mozilla/5.0 (Windows NT 10.0)", **extra):
        body = {"endpoint": self.endpoint(name), "p256dh": P256DH, "auth": AUTH, "user_action": user_action, **extra}
        return self.client.post(self.url("/subscriptions"), json=body, headers={"user-agent": agent})

    def mine(self, endpoint_name: str = ""):
        return [s for s in self.sent if s[0].startswith(f"https://fcm.googleapis.com/fcm/send/{self.tag}-{endpoint_name}")]

    def tick(self, now):
        from app.services.reminders import scheduler

        self.sent.clear()
        with patch("app.services.reminders.service._now", return_value=now):
            scheduler.tick(self.sess, now)
        return self.mine()

    def activate(self, user=None, since=None):
        """Reminders were switched on long before the test's clock."""
        from sqlalchemy import update

        from app.models.reminder import ReminderSetting

        self.sess.execute(update(ReminderSetting).where(ReminderSetting.user_id == (user or self.a).id)
                          .values(active_since=since or at(1, 0)))
        self.sess.commit()

    def test_every_endpoint_needs_a_login(self):
        self.as_(None)
        calls = [("get", "", None), ("put", "/settings", {}), ("post", "/subscriptions", {}), ("delete", "/subscriptions", {}),
                 ("post", "/test", {}), ("post", "/app-sync", {"permission": True}), ("get", "/resume", None)]
        for method, path, body in calls:
            kwargs = {"json": body} if body is not None else {}
            self.assertEqual(self.client.request(method.upper(), self.url(path), **kwargs).status_code, 401, f"{method} {path}")

    def test_off_until_the_student_switches_it_on(self):
        state = self.client.get(self.url()).json()
        self.assertFalse(state["settings"]["enabled"])
        self.assertEqual(state["settings"]["timezone"], "Asia/Tashkent")
        self.assertEqual([s["time"] for s in state["settings"]["slots"]], ["08:00", "12:00", "16:00", "19:00", "21:00"])
        self.assertTrue(state["available"])
        state = self.subscribe(timezone="Europe/Berlin").json()
        self.assertTrue(state["settings"]["enabled"])
        self.assertEqual((state["settings"]["timezone"], state["devices"]), ("Europe/Berlin", 1))
        self.assertNotIn(self.endpoint("pc"), json.dumps(state))

    def test_a_silent_refresh_does_not_switch_on(self):
        state = self.subscribe(user_action=False).json()
        self.assertFalse(state["settings"]["enabled"])
        self.assertEqual(self.tick(at(5, 8, 1)), [])

    def test_validation(self):
        bad = {"endpoint": "https://127.0.0.1/internal", "p256dh": P256DH, "auth": AUTH}
        self.assertEqual(self.client.post(self.url("/subscriptions"), json=bad).status_code, 422)
        self.assertEqual(self.subscribe(extra_field=1).status_code, 422)
        for body in ({"times": {"kurs_1": "8 o'clock"}}, {"times": {"nope": "08:00"}}, {"timezone": "Mars/Base"}, {"other": 1}):
            self.assertEqual(self.client.put(self.url("/settings"), json=body).status_code, 422, body)

    def test_settings_are_stored_and_kinds_can_be_switched_off(self):
        self.subscribe()
        state = self.client.put(self.url("/settings"), json={"kinds": {"kurs": False}, "times": {"wortschatz_1": "13:15"}}).json()
        self.assertFalse(state["settings"]["kinds"]["kurs"])
        self.assertEqual(state["settings"]["slots"][1]["time"], "13:15")
        self.activate()
        self.assertEqual(self.tick(at(5, 8, 1)), [])
        self.assertEqual(self.tick(at(5, 12, 1)), [])
        self.assertEqual(len(self.tick(at(5, 13, 16))), 1)

    def test_one_reminder_goes_out_once_and_texts_rotate(self):
        self.subscribe()
        self.activate()
        first = self.tick(at(5, 8, 1))
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0][1]["url"], "/erinnerung/kurs")
        self.assertEqual(first[0][2], "reminder-kurs")
        self.assertEqual(self.tick(at(5, 8, 2)), [])
        self.assertEqual(self.tick(at(5, 8, 20)), [])
        afternoon = self.tick(at(5, 16, 0))
        self.assertEqual(len(afternoon), 1)
        self.assertNotEqual(afternoon[0][1]["body"], first[0][1]["body"])
        self.assertEqual(len(self.tick(at(6, 8, 0))), 1)

    def test_a_dead_subscription_is_removed(self):
        self.subscribe("pc")
        self.subscribe("old")
        self.subscribe("gone")
        self.status = {self.endpoint("old"): 410, self.endpoint("gone"): 404}
        self.activate()
        self.assertEqual(len(self.tick(at(5, 8, 1))), 3)
        self.assertEqual([s[0] for s in self.tick(at(5, 12, 1))], [self.endpoint("pc")])
        self.assertEqual(self.client.get(self.url()).json()["devices"], 1)

    def test_master_switch_and_blocked_accounts(self):
        self.subscribe()
        self.activate()
        self.client.put(self.url("/settings"), json={"enabled": False})
        self.assertEqual(self.tick(at(5, 8, 1)), [])
        self.client.put(self.url("/settings"), json={"enabled": True})
        self.activate()
        from sqlalchemy import update

        from app.models.user import User

        self.sess.execute(update(User).where(User.id == self.a.id).values(is_banned=True))
        self.sess.commit()
        try:
            self.assertEqual(self.tick(at(6, 8, 1)), [])
        finally:
            self.sess.execute(update(User).where(User.id == self.a.id).values(is_banned=False))
            self.sess.commit()

    def test_another_student_cannot_touch_my_subscription(self):
        self.subscribe("pc")
        self.as_(self.b)
        self.client.request("DELETE", self.url("/subscriptions"), json={"endpoint": self.endpoint("pc")})
        self.assertEqual(self.client.post(self.url("/test"), json={"endpoint": self.endpoint("pc")}).status_code, 409)
        self.assertEqual(self.sent, [])
        self.as_(self.a)
        self.assertEqual(self.client.get(self.url()).json()["devices"], 1)
        self.assertEqual(self.client.request("DELETE", self.url("/subscriptions"), json={"endpoint": self.endpoint("pc")}).status_code, 204)
        self.assertEqual(self.client.get(self.url()).json()["devices"], 0)

    def test_test_message_with_a_pause(self):
        self.assertEqual(self.client.post(self.url("/test"), json={}).status_code, 409)
        self.subscribe()
        response = self.client.post(self.url("/test"), json={})
        self.assertEqual(response.json(), {"sent": 1, "failed": 0})
        self.assertEqual(self.client.post(self.url("/test"), json={}).status_code, 429)

    def test_no_keys_no_subscriptions(self):
        with patch.multiple(settings, VAPID_PUBLIC_KEY="", VAPID_PRIVATE_KEY=""):
            self.assertFalse(self.client.get(self.url()).json()["available"])
            self.assertEqual(self.subscribe().status_code, 503)

    def test_the_android_app_replaces_web_push_on_android(self):
        self.subscribe("pc")
        self.subscribe("phone", agent="Mozilla/5.0 (Linux; Android 14) Chrome/130")
        plan = self.client.post(self.url("/app-sync"), json={"permission": True}).json()
        self.assertTrue(plan["enabled"])
        self.assertEqual(len(plan["slots"]), 5)
        self.assertGreaterEqual(len(plan["texts"]["kurs"]["bodies"]), 7)
        now = datetime.now(timezone.utc)
        self.activate(since=now - timedelta(days=60))
        from app.services.reminders import service

        row = service.get_setting(self.sess, self.a.id)
        self.sess.refresh(row)
        self.assertEqual([s.endpoint for s in service.targets(self.sess, row, self.a.id, now)], [self.endpoint("pc")])
        self.assertEqual(len(service.targets(self.sess, row, self.a.id, now + timedelta(days=31))), 2)  # app gone quiet
        self.client.post(self.url("/app-sync"), json={"permission": False})
        self.sess.refresh(row)
        self.assertEqual(len(service.targets(self.sess, row, self.a.id, now)), 2)

    def test_resume_leads_to_the_lesson_the_student_stopped_at(self):
        self.assertEqual(self.client.get(self.url("/resume")).json(), {"path": "/kurse"})
        from sqlalchemy import delete, select

        from app.models.course import Course
        from app.models.lesson import Lesson
        from app.models.module import Module
        from app.models.student_progress import StudentProgress

        course = self.sess.scalar(select(Course).limit(1))
        self.assertIsNotNone(course, "the test database needs one course")
        module = Module(course_id=course.id, title=f"rem {self.tag}", number=900, order_index=900, is_active=True)
        self.sess.add(module)
        self.sess.flush()
        one, two = (Lesson(module_id=module.id, number=n, title=f"rem {n}", duration=0, is_free=False, is_published=True) for n in (1, 2))
        self.sess.add_all([one, two])
        self.sess.flush()
        row = StudentProgress(user_id=self.a.id, lesson_id=one.id, lesson_completed=False)
        self.sess.add(row)
        self.sess.commit()
        try:
            self.assertEqual(self.client.get(self.url("/resume")).json(), {"path": f"/weg/{one.id}"})
            row.lesson_completed = True
            self.sess.commit()
            self.assertEqual(self.client.get(self.url("/resume")).json(), {"path": f"/weg/{two.id}"})
        finally:
            self.sess.rollback()
            self.sess.execute(delete(StudentProgress).where(StudentProgress.lesson_id.in_([one.id, two.id])))
            self.sess.execute(delete(Lesson).where(Lesson.module_id == module.id))
            self.sess.execute(delete(Module).where(Module.id == module.id))
            self.sess.commit()


if __name__ == "__main__":
    unittest.main()
