"""Phone verification flows against PostgreSQL (VIZU_WB_TEST_DB_URL, migrated to c4e8b2a7d915): SMS OTP, Telegram contact share, limits,
duplicates, concurrency, profile change, registration / login compatibility, settings and the audited override. SMS goes to the mock
provider's outbox and Telegram to a fake Bot API: no network, no real SMS credit, no real bot."""

import os
import random
import re
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class FakeBotApi:
    def __init__(self):
        self.sent: list[tuple[int, str, dict | None]] = []

    def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append((chat_id, text, reply_markup))

    @property
    def last_text(self):
        return self.sent[-1][1] if self.sent else None


def tg_message(sender_id, text=None, contact=None, chat_type="private", chat_id=None, is_bot=False):
    msg = {"message_id": 1, "from": {"id": sender_id, "is_bot": is_bot, "first_name": "T"}, "chat": {"id": sender_id if chat_id is None else chat_id, "type": chat_type}}
    if text is not None:
        msg["text"] = text
    if contact is not None:
        msg["contact"] = contact
    return {"update_id": 1, "message": msg}


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class PhoneVerificationBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=10), expire_on_commit=False)
        cls.user_ids: list = []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting
        from app.models.audit_log import AuditLog
        from app.models.auth_rate_limit_event import AuthRateLimitEvent
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(cls.user_ids) | AuditLog.target_user_id.in_(cls.user_ids)))
            db.execute(delete(AuthRateLimitEvent).where(AuthRateLimitEvent.action.in_(("pv_start", "pv_limited"))))
            db.execute(delete(AppSetting).where(AppSetting.key == "phone_verification"))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.commit()
        cls.Session.kw["bind"].dispose()  # every subclass owns an engine: give its connections back (a long full run otherwise exhausts max_connections)

    def setUp(self):
        from sqlalchemy import delete

        from app.core.config import settings
        from app.models.app_setting import AppSetting
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        self._patch = patch.multiple(
            settings, SMS_PROVIDER="mock", APP_ENV="test", TELEGRAM_BOT_TOKEN="123:test-token", TELEGRAM_BOT_USERNAME="vizu_test_bot", TELEGRAM_WEBHOOK_SECRET="wh-secret"
        )
        self._patch.start()
        providers.reset_cache()
        MockSmsProvider.reset()
        self.tg1, self.tg2 = random.sample(range(10**9, 10**10), 2)  # Telegram ids: unique per test, like real people
        self.ip = f"10.{random.randint(1, 250)}.{random.randint(1, 250)}.{random.randint(1, 250)}"
        with self.Session() as db:
            db.execute(delete(AppSetting).where(AppSetting.key == "phone_verification"))
            db.commit()

    def tearDown(self):
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        self._patch.stop()
        providers.reset_cache()
        MockSmsProvider.reset()

    # ------------------------------------------------------------ helpers
    @staticmethod
    def phone() -> str:
        return "+9989" + "".join(random.choice("0123456789") for _ in range(8))

    def make_user(self, phone: str | None = None, role: str = "STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        with self.Session() as db:
            user = User(
                email=f"pv-{tag}@vizu-statistics.org.uz", username=f"pv_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                role=role, is_banned=False, preferred_language="uz", phone_number=phone,
            )
            db.add(user)
            db.commit()
            self.user_ids.append(user.id)
            return user.id

    def run_service(self, fn, uid, *args, **kwargs):
        from app.models.user import User

        with self.Session() as db:
            return fn(db, db.get(User, uid), *args, **kwargs)

    def start(self, uid, channel, phone):
        from app.services.verification import service

        return self.run_service(service.start, uid, channel, phone, self.ip)

    def verify(self, uid, code):
        from app.services.verification import service

        return self.run_service(service.verify_code, uid, code)

    def otp(self) -> str:
        from app.services.verification.providers.mock import MockSmsProvider

        return re.search(r"\b(\d{6})\b", MockSmsProvider.outbox[-1][1]).group(1)

    def user(self, uid):
        from app.models.user import User

        with self.Session() as db:
            return db.get(User, uid)

    def challenges(self, uid):
        from sqlalchemy import select

        from app.models.phone_verification_challenge import PhoneVerificationChallenge as C

        with self.Session() as db:
            return list(db.scalars(select(C).where(C.user_id == uid).order_by(C.created_at)).all())

    def age(self, uid, seconds=0, expire=False):
        """Pretend time passed: move the user's challenges back (cooldown) or expire them."""
        from sqlalchemy import update

        from app.models.phone_verification_challenge import PhoneVerificationChallenge as C

        with self.Session() as db:
            values = {"created_at": C.created_at - timedelta(seconds=seconds)}
            if expire:
                values["expires_at"] = C.expires_at - timedelta(seconds=3600)
            db.execute(update(C).where(C.user_id == uid).values(**values))
            db.commit()

    def code_of(self, exc_info):
        return exc_info.exception.detail

    def assertRaisesCode(self, code, fn, *args, **kwargs):
        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as ctx:
            fn(*args, **kwargs)
        self.assertEqual(ctx.exception.detail, code)
        return ctx.exception

    def tg_start(self, uid, phone):
        result = self.start(uid, "telegram", phone)
        return result["deep_link"].split("start=v_", 1)[1]

    def handle(self, update, api=None):
        from app.services.verification import telegram_bot

        api = api or FakeBotApi()
        with self.Session() as db:
            telegram_bot.handle_update(db, update, api)
        return api


class TestSmsFlow(PhoneVerificationBase):
    def test_valid_otp_verifies_and_stores_only_a_hash(self):
        uid, phone = self.make_user(), self.phone()
        result = self.start(uid, "sms", f"{phone[4:6]} {phone[6:9]} {phone[9:11]} {phone[11:13]}")  # typed as a local number
        self.assertEqual(result["channel"], "sms")
        self.assertNotIn("code", result)
        self.assertNotIn("otp", result)
        code = self.otp()
        done = self.verify(uid, code)
        self.assertEqual(done["status"], "verified")
        user = self.user(uid)
        self.assertEqual(user.phone_verified_number, phone)
        self.assertEqual(user.phone_number, phone)
        self.assertEqual(user.phone_verification_method, "sms")
        self.assertIsNotNone(user.phone_verified_at)
        (challenge,) = self.challenges(uid)
        self.assertEqual(challenge.status, "verified")
        self.assertNotEqual(challenge.code_hash, code)
        self.assertEqual(len(challenge.code_hash), 64)

    def test_wrong_code_counts_attempts_and_five_wrong_codes_burn_the_challenge(self):
        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        real = self.otp()
        wrong = "000000" if real != "000000" else "111111"
        for _ in range(4):
            self.assertRaisesCode("CODE_INVALID", self.verify, uid, wrong)
        self.assertRaisesCode("TOO_MANY_ATTEMPTS", self.verify, uid, wrong)
        (challenge,) = self.challenges(uid)
        self.assertEqual((challenge.status, challenge.attempts), ("failed", 5))
        self.assertRaisesCode("NO_PENDING_CHALLENGE", self.verify, uid, real)  # the right code no longer works either
        self.assertIsNone(self.user(uid).phone_verified_number)

    def test_expired_code_is_refused(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        code = self.otp()
        self.age(uid, expire=True)
        self.assertRaisesCode("CODE_EXPIRED", self.verify, uid, code)
        self.assertEqual(self.challenges(uid)[0].status, "expired")

    def test_code_is_one_time(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        code = self.otp()
        self.verify(uid, code)
        self.assertRaisesCode("NO_PENDING_CHALLENGE", self.verify, uid, code)

    def test_malformed_codes_do_not_verify(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        for bad in ("abcdef", "12345 ", "", "１２３４５６"):
            self.assertRaisesCode("CODE_INVALID", self.verify, uid, bad)

    def test_resend_cooldown_then_new_code_supersedes_the_old_one(self):
        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        first = self.otp()
        exc = self.assertRaisesCode("RESEND_COOLDOWN", self.start, uid, "sms", phone)
        self.assertGreaterEqual(int(exc.headers["Retry-After"]), 1)
        self.age(uid, seconds=61)
        from app.services.verification import service

        self.run_service(service.resend, uid, self.ip)
        second = self.otp()
        statuses = [c.status for c in self.challenges(uid)]
        self.assertEqual(statuses, ["superseded", "pending"])
        if first != second:
            self.assertRaisesCode("CODE_INVALID", self.verify, uid, first)
        self.assertEqual(self.verify(uid, second)["status"], "verified")
        self.assertEqual(self.challenges(uid)[1].resend_count, 1)

    def test_max_three_sms_per_hour_per_phone(self):
        phone = self.phone()
        users = [self.make_user() for _ in range(4)]
        for uid in users[:3]:
            self.start(uid, "sms", phone)
        exc = self.assertRaisesCode("RATE_LIMITED", self.start, users[3], "sms", phone)
        self.assertIn("Retry-After", exc.headers)

    def test_per_account_hourly_limit(self):
        uid = self.make_user()
        for _ in range(5):
            self.start(uid, "telegram", self.phone())
        self.assertRaisesCode("RATE_LIMITED", self.start, uid, "telegram", self.phone())

    def test_per_ip_hourly_limit(self):
        for _ in range(10):
            self.start(self.make_user(), "telegram", self.phone())
        self.assertRaisesCode("RATE_LIMITED", self.start, self.make_user(), "telegram", self.phone())
        self.ip = "10.1.1.1" if self.ip != "10.1.1.1" else "10.1.1.2"  # another address is not affected
        self.start(self.make_user(), "telegram", self.phone())

    def test_provider_failure_marks_the_challenge_and_allows_an_immediate_retry(self):
        from app.services.verification.providers.mock import MockSmsProvider

        uid, phone = self.make_user(), self.phone()
        for mode in ("fail", "timeout"):
            MockSmsProvider.mode = mode
            self.assertRaisesCode("SMS_SEND_FAILED", self.start, uid, "sms", phone)
        failed = self.challenges(uid)
        self.assertEqual([c.status for c in failed], ["send_failed", "send_failed"])
        self.assertEqual([c.failure_reason for c in failed], ["PROVIDER_REJECTED", "PROVIDER_TIMEOUT"])
        MockSmsProvider.mode = "ok"
        self.start(uid, "sms", phone)  # no 60 s wait after a failed send
        self.assertEqual(self.verify(uid, self.otp())["status"], "verified")

    def test_sms_channel_unavailable_without_a_provider(self):
        from app.core.config import settings

        with patch.multiple(settings, SMS_PROVIDER=""):
            self.assertRaisesCode("CHANNEL_UNAVAILABLE", self.start, self.make_user(), "sms", self.phone())

    def test_channel_can_be_switched_off_by_the_admin(self):
        from app.services.verification import settings as vsettings

        with self.Session() as db:
            cfg = vsettings.load(db)
            cfg.sms_enabled = False
            vsettings.save(db, cfg, None)
        self.assertRaisesCode("CHANNEL_UNAVAILABLE", self.start, self.make_user(), "sms", self.phone())
        self.assertRaisesCode("INVALID_CHANNEL", self.start, self.make_user(), "carrier-pigeon", self.phone())

    def test_invalid_phone_is_refused(self):
        uid = self.make_user()
        for bad in ("12", "abc", "+0000000000", ""):
            self.assertRaisesCode("PHONE_INVALID", self.start, uid, "sms", bad)

    def test_phone_registered_account_can_only_verify_its_login_number(self):
        from app.models.user import User

        uid, phone = self.make_user(), self.phone()
        with self.Session() as db:
            db.get(User, uid).login_phone = phone
            db.commit()
        self.assertRaisesCode("PHONE_MISMATCH_LOGIN", self.start, uid, "sms", self.phone())
        self.start(uid, "sms", phone)
        self.assertEqual(self.verify(uid, self.otp())["status"], "verified")

    def test_login_number_verified_by_another_account_lets_this_account_prove_its_own_number(self):
        from app.models.user import User

        shared, own = self.phone(), self.phone()
        owner, student = self.make_user(), self.make_user()
        self.start(owner, "sms", shared)
        self.verify(owner, self.otp())
        with self.Session() as db:
            db.get(User, student).login_phone = shared
            db.commit()
        self.start(student, "sms", own)
        self.assertEqual(self.verify(student, self.otp())["status"], "verified")
        self.assertEqual(self.user(student).phone_verified_number, own)
        self.assertEqual(self.user(student).login_phone, shared)  # sign-in identifier untouched, nothing merged
        self.assertEqual(self.user(owner).phone_verified_number, shared)
        self.assertRaisesCode("ALREADY_VERIFIED", self.start, student, "sms", own)

    def test_already_verified_number_is_reported_to_its_own_account(self):
        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        self.verify(uid, self.otp())
        self.assertRaisesCode("ALREADY_VERIFIED", self.start, uid, "sms", phone)


class TestDuplicatesAndEnumeration(PhoneVerificationBase):
    def test_second_account_cannot_take_a_verified_number_and_only_learns_it_after_proving_possession(self):
        phone = self.phone()
        owner, other = self.make_user(), self.make_user()
        self.start(owner, "sms", phone)
        self.verify(owner, self.otp())
        started = self.start(other, "sms", phone)  # same answer as for a free number: nothing is revealed here
        self.assertEqual(set(started), {"channel", "phone_masked", "expires_at", "resend_available_at"})
        self.assertRaisesCode("PHONE_ALREADY_VERIFIED", self.verify, other, self.otp())
        self.assertIsNone(self.user(other).phone_verified_number)
        self.assertEqual(self.user(owner).phone_verified_number, phone)
        self.assertEqual(self.challenges(other)[0].failure_reason, "PHONE_TAKEN")

    def test_start_response_is_identical_for_free_and_taken_numbers(self):
        taken = self.phone()
        owner = self.make_user()
        self.start(owner, "sms", taken)
        self.verify(owner, self.otp())
        free_keys = set(self.start(self.make_user(), "sms", self.phone()))
        taken_keys = set(self.start(self.make_user(), "sms", taken))
        self.assertEqual(free_keys, taken_keys)

    def test_unique_index_holds_for_simultaneous_completions(self):
        phone = self.phone()
        a, b = self.make_user(), self.make_user()
        self.start(a, "sms", phone)
        code_a = self.otp()
        self.start(b, "sms", phone)
        code_b = self.otp()
        barrier = threading.Barrier(2)

        def go(uid, code):
            barrier.wait()
            try:
                return self.verify(uid, code)["status"]
            except Exception as exc:  # HTTPException
                return exc.detail

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda args: go(*args), [(a, code_a), (b, code_b)]))
        self.assertEqual(sorted(results), ["PHONE_ALREADY_VERIFIED", "verified"])

    def test_double_submit_of_the_same_correct_code_verifies_once(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        code = self.otp()
        barrier = threading.Barrier(2)

        def go():
            barrier.wait()
            try:
                return self.verify(uid, code)["status"]
            except Exception as exc:
                return exc.detail

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: go(), range(2)))
        self.assertEqual(sorted(results), ["NO_PENDING_CHALLENGE", "verified"])

    def test_duplicate_start_requests_send_one_sms(self):
        from app.services.verification.providers.mock import MockSmsProvider

        uid, phone = self.make_user(), self.phone()
        barrier = threading.Barrier(2)

        def go():
            barrier.wait()
            try:
                return self.start(uid, "sms", phone)["channel"]
            except Exception as exc:
                return exc.detail

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: go(), range(2)))
        self.assertEqual(sorted(results), ["RESEND_COOLDOWN", "sms"])
        self.assertEqual(len(MockSmsProvider.outbox), 1)
        self.assertEqual([c.status for c in self.challenges(uid)], ["pending"])


class TestTelegramFlow(PhoneVerificationBase):
    def test_start_returns_a_one_time_deep_link_and_stores_only_a_token_hash(self):
        uid = self.make_user()
        result = self.start(uid, "telegram", self.phone())
        self.assertTrue(result["deep_link"].startswith("https://t.me/vizu_test_bot?start=v_"))
        token = result["deep_link"].split("start=v_", 1)[1]
        (challenge,) = self.challenges(uid)
        self.assertIsNotNone(challenge.token_hash)
        self.assertNotEqual(challenge.token_hash, token)
        self.assertNotIn(token, challenge.token_hash)
        self.assertIsNone(challenge.code_hash)

    def test_full_flow_start_then_own_contact_verifies(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        api = self.handle(tg_message(self.tg1, f"/start v_{token}"))
        self.assertTrue(api.sent[-1][2]["keyboard"][0][0]["request_contact"])  # the native "share contact" button
        self.assertEqual(self.challenges(uid)[0].telegram_user_id, self.tg1)
        status = self.run_service(__import__("app.services.verification.service", fromlist=["x"]).status, uid)
        self.assertEqual(status["pending"]["telegram_state"], "waiting_contact")
        api = self.handle(tg_message(self.tg1, contact={"phone_number": phone.lstrip("+"), "first_name": "T", "user_id": self.tg1}))
        user = self.user(uid)
        self.assertEqual((user.phone_verified_number, user.phone_verification_method), (phone, "telegram"))
        self.assertIn("muvaffaqiyatli", api.last_text)
        self.assertEqual(self.challenges(uid)[0].status, "verified")

    def test_contact_of_another_person_is_never_accepted(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        # forwarded / picked from the address book: Telegram gives the OTHER person's user id (the number itself matches the form!)
        self.handle(tg_message(self.tg1, contact={"phone_number": phone, "first_name": "Victim", "user_id": 777}))
        # a bare vCard without any user id
        self.handle(tg_message(self.tg1, contact={"phone_number": phone, "first_name": "Victim"}))
        self.assertIsNone(self.user(uid).phone_verified_number)
        challenge = self.challenges(uid)[0]
        self.assertEqual((challenge.status, challenge.attempts), ("pending", 2))

    def test_own_contact_with_a_different_number_is_refused(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        api = self.handle(tg_message(self.tg1, contact={"phone_number": self.phone(), "first_name": "T", "user_id": self.tg1}))
        self.assertIn("mos kelmadi", api.last_text)
        self.assertIsNone(self.user(uid).phone_verified_number)

    def test_another_telegram_account_cannot_use_a_forwarded_link(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        api = self.handle(tg_message(self.tg2, f"/start v_{token}"))  # the link reached somebody else
        self.assertIn("yaroqsiz", api.last_text)
        self.assertEqual(self.challenges(uid)[0].telegram_user_id, self.tg1)
        api = self.handle(tg_message(self.tg2, contact={"phone_number": phone, "first_name": "X", "user_id": self.tg2}))
        self.assertIsNone(self.user(uid).phone_verified_number)
        self.assertIn("Avval", api.last_text)

    def test_link_and_contact_cannot_be_replayed_after_success(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        contact = {"phone_number": phone, "first_name": "T", "user_id": self.tg1}
        self.handle(tg_message(self.tg1, contact=contact))
        self.assertEqual(self.user(uid).phone_verification_method, "telegram")
        stamp = self.user(uid).phone_verified_at
        api = self.handle(tg_message(self.tg1, f"/start v_{token}"))
        self.assertIn("yaroqsiz", api.last_text)
        api = self.handle(tg_message(self.tg1, contact=contact))
        self.assertIn("Avval", api.last_text)
        self.assertEqual(self.user(uid).phone_verified_at, stamp)

    def test_expired_link_is_refused(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        self.age(uid, expire=True)
        api = self.handle(tg_message(self.tg1, f"/start v_{token}"))
        self.assertIn("yaroqsiz", api.last_text)
        self.assertEqual(self.challenges(uid)[0].status, "expired")

    def test_unknown_token_and_contact_without_a_link_are_refused(self):
        api = self.handle(tg_message(self.tg1, "/start v_" + "A" * 32))
        self.assertIn("yaroqsiz", api.last_text)
        api = self.handle(tg_message(self.tg1, contact={"phone_number": self.phone(), "first_name": "T", "user_id": self.tg1}))
        self.assertIn("Avval", api.last_text)

    def test_non_private_chats_bots_and_garbage_are_ignored(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        for update in (
            tg_message(self.tg1, f"/start v_{token}", chat_type="group", chat_id=-100),
            tg_message(self.tg1, f"/start v_{token}", chat_id=999),  # chat is not the sender's private chat
            tg_message(self.tg1, f"/start v_{token}", is_bot=True),
            {"update_id": 1},
            {"message": "not a dict"},
            {"message": {"from": {"id": "x"}, "chat": {"id": "x", "type": "private"}}},
        ):
            api = self.handle(update)
            self.assertEqual(api.sent, [])
        self.assertIsNone(self.challenges(uid)[0].telegram_user_id)

    def test_five_wrong_contacts_use_up_the_challenge(self):
        uid, phone = self.make_user(), self.phone()
        token = self.tg_start(uid, phone)
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        for _ in range(5):
            self.handle(tg_message(self.tg1, contact={"phone_number": phone, "first_name": "V", "user_id": 1}))
        self.assertEqual(self.challenges(uid)[0].status, "failed")
        api = self.handle(tg_message(self.tg1, contact={"phone_number": phone, "first_name": "T", "user_id": self.tg1}))
        self.assertIsNone(self.user(uid).phone_verified_number)
        self.assertIn("Avval", api.last_text)

    def test_number_verified_elsewhere_is_not_taken_over_by_telegram(self):
        phone = self.phone()
        owner, other = self.make_user(), self.make_user()
        self.start(owner, "sms", phone)
        self.verify(owner, self.otp())
        token = self.tg_start(other, phone)
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        api = self.handle(tg_message(self.tg1, contact={"phone_number": phone, "first_name": "T", "user_id": self.tg1}))
        self.assertIn("allaqachon", api.last_text)
        self.assertIsNone(self.user(other).phone_verified_number)

    def test_new_link_supersedes_the_old_one(self):
        uid, phone = self.make_user(), self.phone()
        old = self.tg_start(uid, phone)
        new = self.tg_start(uid, phone)
        api = self.handle(tg_message(self.tg1, f"/start v_{old}"))
        self.assertIn("yaroqsiz", api.last_text)
        api = self.handle(tg_message(self.tg1, f"/start v_{new}"))
        self.assertIn("pastdagi tugma", api.last_text)

    def test_telegram_unavailable_without_bot_settings(self):
        from app.core.config import settings

        with patch.multiple(settings, TELEGRAM_WEBHOOK_SECRET=""):
            self.assertRaisesCode("CHANNEL_UNAVAILABLE", self.start, self.make_user(), "telegram", self.phone())


class TestAccountIntegration(PhoneVerificationBase):
    def test_changing_the_profile_phone_clears_verification_but_keeping_it_does_not(self):
        from app.schemas.auth.user import ProfileUpdateRequest
        from app.services.auth.service import update_profile

        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        self.verify(uid, self.otp())
        self.run_service(update_profile, uid, ProfileUpdateRequest(phone_number=phone.replace("+998", "+998 ")))  # same number, other spelling
        self.assertEqual(self.user(uid).phone_verified_number, phone)
        self.run_service(update_profile, uid, ProfileUpdateRequest(phone_number=self.phone()))
        user = self.user(uid)
        self.assertEqual((user.phone_verified_number, user.phone_verified_at, user.phone_verification_method), (None, None, None))

    def test_registration_and_login_still_work_and_nobody_is_auto_verified(self):
        from app.schemas.auth.user import UserRegister
        from app.services.auth.service import authenticate_user, create_user

        phone = self.phone()
        with self.Session() as db:
            user = create_user(db, UserRegister(identifier=phone, password="secret1", full_name="Test Student"))
            self.user_ids.append(user.id)
            self.assertIsNone(user.phone_verified_number)
            self.assertIsNone(user.phone_verified_at)
            self.assertTrue(user.is_verified)  # the historical flag is untouched
            self.assertEqual(authenticate_user(db, phone, "secret1").id, user.id)
        with self.Session() as db:
            email = f"pv-{uuid.uuid4().hex[:8]}@example.org"
            user = create_user(db, UserRegister(identifier=email, password="secret1", full_name="Mail Student"))
            self.user_ids.append(user.id)
            self.assertIsNone(user.phone_verified_number)
            self.assertEqual(authenticate_user(db, email, "secret1").id, user.id)

    def test_existing_users_without_verification_columns_set_stay_unverified_in_status(self):
        from app.services.verification import service

        uid = self.make_user(phone=self.phone())
        status = self.run_service(service.status, uid)
        self.assertFalse(status["verified"])
        self.assertIsNone(status["phone_masked"])
        self.assertEqual(sorted(status["channels"]), ["sms", "telegram"])

    def test_status_masks_the_number_and_reports_the_pending_challenge(self):
        from app.services.verification import service

        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        pending = self.run_service(service.status, uid)["pending"]
        self.assertEqual(pending["channel"], "sms")
        self.assertEqual(pending["attempts_left"], 5)
        self.assertNotIn(phone, str(pending))
        self.assertIn("*", pending["phone_masked"])
        self.verify(uid, self.otp())
        done = self.run_service(service.status, uid)
        self.assertTrue(done["verified"])
        self.assertIsNone(done["pending"])
        self.assertNotIn(phone, str(done))

    def test_sensitive_action_gate(self):
        from app.services.verification import service
        from app.services.verification import settings as vsettings

        uid = self.make_user()
        self.run_service(service.ensure_verified_for, uid, "wallet")  # nothing is required by default
        with self.Session() as db:
            cfg = vsettings.load(db)
            cfg.required_actions = ["wallet"]
            vsettings.save(db, cfg, None)
        self.assertRaisesCode("PHONE_VERIFICATION_REQUIRED", self.run_service, service.ensure_verified_for, uid, "wallet")
        self.run_service(service.ensure_verified_for, uid, "payment")  # not listed
        self.start(uid, "sms", self.phone())
        self.verify(uid, self.otp())
        self.run_service(service.ensure_verified_for, uid, "wallet")

    def test_audit_rows_never_contain_codes_tokens_or_full_numbers(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        code = self.otp()
        self.verify(uid, code)
        token = self.tg_start(self.make_user(), self.phone())
        with self.Session() as db:
            rows = db.scalars(select(AuditLog).where(AuditLog.target_user_id == uid)).all()
            actions = {r.action for r in rows}
            blob = " ".join(r.details or "" for r in rows) + " ".join(r.details or "" for r in db.scalars(select(AuditLog).where(AuditLog.action.like("phone_verification_%"))).all())
        self.assertTrue({"phone_verification_started", "phone_verification_verified"} <= actions)
        self.assertNotIn(code, blob)
        self.assertNotIn(token, blob)
        self.assertNotIn(phone, blob)


class TestAdminService(PhoneVerificationBase):
    def admin(self):
        return self.make_user(role="SUPER_ADMIN")

    def run_admin(self, fn, admin_id, *args, **kwargs):
        from app.models.user import User

        with self.Session() as db:
            return fn(db, db.get(User, admin_id), *args, **kwargs)

    def test_overview_counts_and_never_exposes_secrets(self):
        from app.services.verification import admin

        with self.Session() as db:
            before = admin.overview(db)
        a, b = self.make_user(), self.make_user()
        self.start(a, "sms", self.phone())
        self.verify(a, self.otp())
        token = self.tg_start(b, (p := self.phone()))
        self.handle(tg_message(self.tg1, f"/start v_{token}"))
        self.handle(tg_message(self.tg1, contact={"phone_number": p, "first_name": "T", "user_id": self.tg1}))
        with self.Session() as db:
            after = admin.overview(db)
        self.assertEqual(after["verified_sms"], before["verified_sms"] + 1)
        self.assertEqual(after["verified_telegram"], before["verified_telegram"] + 1)
        self.assertEqual(after["verified_total"], before["verified_total"] + 2)
        self.assertTrue(after["provider"]["sms_configured"])
        text = str(after)
        for secret in ("wh-secret", "123:test-token", self.ip):
            self.assertNotIn(secret, text)
        self.assertIn("vizu_test_bot", text)  # the public bot name is fine

    def test_settings_update_is_validated_audited_and_applied(self):
        from app.services.verification import admin, service

        admin_id = self.admin()
        out = self.run_admin(admin.update_settings, admin_id, {"resend_cooldown_seconds": 90, "default_channel": "telegram"}, self.ip)
        self.assertEqual((out["resend_cooldown_seconds"], out["default_channel"]), (90, "telegram"))
        self.assertRaisesCode("SETTING_OUT_OF_RANGE", self.run_admin, admin.update_settings, admin_id, {"resend_cooldown_seconds": 5}, self.ip)
        self.assertRaisesCode("SETTING_OUT_OF_RANGE", self.run_admin, admin.update_settings, admin_id, {"expiry_seconds": 99999}, self.ip)
        self.assertRaisesCode("INVALID_CHANNEL", self.run_admin, admin.update_settings, admin_id, {"default_channel": "fax"}, self.ip)
        uid = self.make_user()
        self.assertEqual(self.run_service(service.status, uid)["default_channel"], "telegram")
        with self.Session() as db:
            actions = {r["action"] for r in admin.audit_records(db, 300)}
        self.assertIn("phone_verification_settings_changed", actions)

    def test_cooldown_setting_changes_the_resend_wait(self):
        from app.services.verification import admin

        self.run_admin(admin.update_settings, self.admin(), {"resend_cooldown_seconds": 120}, self.ip)
        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        self.age(uid, seconds=90)
        self.assertRaisesCode("RESEND_COOLDOWN", self.start, uid, "sms", phone)
        self.age(uid, seconds=40)
        self.start(uid, "sms", phone)

    def test_challenge_list_is_masked(self):
        from app.services.verification import admin

        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        with self.Session() as db:
            rows = admin.recent_challenges(db, 50)
        mine = [r for r in rows if r["user_id"] == str(uid)]
        self.assertEqual(len(mine), 1)
        self.assertNotIn(phone, str(rows))
        self.assertNotIn("code_hash", mine[0])

    def test_override_needs_a_reason_uses_the_account_number_and_is_audited(self):
        from app.services.verification import admin

        admin_id, phone = self.admin(), self.phone()
        uid = self.make_user(phone=phone)
        self.assertRaisesCode("REASON_REQUIRED", self.run_admin, admin.override, admin_id, uid, "short", self.ip)
        out = self.run_admin(admin.override, admin_id, uid, "Verified by phone call at the office", self.ip)
        self.assertEqual(out["method"], "admin_override")
        user = self.user(uid)
        self.assertEqual((user.phone_verified_number, user.phone_verification_method), (phone, "admin_override"))
        with self.Session() as db:
            rows = [r for r in admin.audit_records(db, 300) if r["action"] == "phone_verification_override" and r["target_user_id"] == str(uid)]
        self.assertEqual(len(rows), 1)
        self.assertIn("office", rows[0]["details"])
        self.assertNotIn(phone, rows[0]["details"])
        self.assertEqual(rows[0]["actor_id"], str(admin_id))

    def test_override_without_a_number_and_for_a_taken_number_is_refused(self):
        from app.services.verification import admin

        admin_id = self.admin()
        self.assertRaisesCode("NO_PHONE", self.run_admin, admin.override, admin_id, self.make_user(), "Reason long enough", self.ip)
        phone = self.phone()
        first, second = self.make_user(phone=phone), self.make_user(phone=phone)
        self.run_admin(admin.override, admin_id, first, "Reason long enough", self.ip)
        self.assertRaisesCode("PHONE_ALREADY_VERIFIED", self.run_admin, admin.override, admin_id, second, "Reason long enough", self.ip)
        self.assertRaisesCode("USER_NOT_FOUND", self.run_admin, admin.override, admin_id, uuid.uuid4(), "Reason long enough", self.ip)


if __name__ == "__main__":
    unittest.main()
