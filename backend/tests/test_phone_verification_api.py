"""Phone verification over HTTP (/api/v1): authentication on every endpoint, the Telegram webhook secret, admin RBAC, and the full SMS flow
through the real routers. PostgreSQL (VIZU_WB_TEST_DB_URL) + httpx; SMS = mock outbox, no network."""

import os
import re
import unittest
import uuid
from unittest.mock import patch

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
try:
    import httpx  # noqa: F401

    HAVE_HTTPX = True
except ImportError:  # the server has no httpx; these tests only run locally
    HAVE_HTTPX = False

API = "/api/v1"
USER_ENDPOINTS = (
    ("POST", "/auth/phone-verification/start", {"phone": "+998901234567", "channel": "sms"}),
    ("POST", "/auth/phone-verification/telegram/start", {"phone": "+998901234567"}),
    ("POST", "/auth/phone-verification/sms/start", {"phone": "+998901234567"}),
    ("POST", "/auth/phone-verification/verify", {"code": "123456"}),
    ("POST", "/auth/phone-verification/resend", None),
    ("GET", "/auth/phone-verification/status", None),
)
ADMIN_READ = (("GET", "/admin/phone-verification/overview", None),)
ADMIN_SUPER = (
    ("PUT", "/admin/phone-verification/settings", {"sms_enabled": True}),
    ("GET", "/admin/phone-verification/challenges", None),
    ("GET", "/admin/phone-verification/audit", None),
    ("POST", f"/admin/phone-verification/users/{uuid.uuid4()}/override", {"reason": "long enough reason"}),
)


@unittest.skipUnless(DB_URL and HAVE_HTTPX, "integration test: needs VIZU_WB_TEST_DB_URL and httpx")
class TestPhoneVerificationApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.main import app

        cls.client = TestClient(app)
        cls.Session = sessionmaker(bind=create_engine(DB_URL), expire_on_commit=False)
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

    def setUp(self):
        from app.core.config import settings
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        self._patch = patch.multiple(
            settings, SMS_PROVIDER="mock", APP_ENV="test", TELEGRAM_BOT_TOKEN="123:t", TELEGRAM_BOT_USERNAME="vizu_test_bot", TELEGRAM_WEBHOOK_SECRET="wh-secret"
        )
        self._patch.start()
        providers.reset_cache()
        MockSmsProvider.reset()

    def tearDown(self):
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        self._patch.stop()
        providers.reset_cache()
        MockSmsProvider.reset()

    def make(self, role="STUDENT"):
        from app.core.security.jwt import create_user_token
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        with self.Session() as db:
            user = User(email=f"pva-{tag}@vizu-statistics.org.uz", username=f"pva_{tag}", password_hash="x", is_active=True, is_verified=True,
                        is_superuser=False, role=role, is_banned=False, preferred_language="uz")
            db.add(user)
            db.commit()
            self.user_ids.append(user.id)
            return user.id, {"Authorization": f"Bearer {create_user_token(user)}"}

    def call(self, method, path, body, headers=None):
        return self.client.request(method, API + path, json=body, headers=headers or {})

    def test_every_user_endpoint_requires_authentication(self):
        for method, path, body in USER_ENDPOINTS:
            self.assertEqual(self.call(method, path, body).status_code, 401, path)

    def test_admin_endpoints_require_authentication_and_the_right_role(self):
        _, student = self.make("STUDENT")
        _, support = self.make("SUPPORT")
        for method, path, body in ADMIN_READ + ADMIN_SUPER:
            self.assertEqual(self.call(method, path, body).status_code, 401, path)
            self.assertEqual(self.call(method, path, body, student).status_code, 403, path)
        # staff with panel access may read the counters but not change anything or see challenges / audit / override
        self.assertEqual(self.call("GET", "/admin/phone-verification/overview", None, support).status_code, 200)
        for method, path, body in ADMIN_SUPER:
            self.assertEqual(self.call(method, path, body, support).status_code, 403, path)

    def test_unknown_fields_and_bad_channels_are_rejected(self):
        _, headers = self.make()
        self.assertEqual(self.call("POST", "/auth/phone-verification/start", {"phone": "+998901234567", "channel": "fax"}, headers).status_code, 422)
        self.assertEqual(self.call("POST", "/auth/phone-verification/sms/start", {"phone": "+998901234567", "user_id": str(uuid.uuid4())}, headers).status_code, 422)
        self.assertEqual(self.call("POST", "/auth/phone-verification/verify", {"code": "12345"}, headers).status_code, 422)

    def test_sms_flow_over_http_and_the_otp_is_never_in_a_response(self):
        from app.services.verification.providers.mock import MockSmsProvider

        _, headers = self.make()
        phone = "+9989" + uuid.uuid4().int.__str__()[:8]
        started = self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers)
        self.assertEqual(started.status_code, 200, started.text)
        code = re.search(r"\b(\d{6})\b", MockSmsProvider.outbox[-1][1]).group(1)
        self.assertNotIn(code, started.text)
        status = self.call("GET", "/auth/phone-verification/status", None, headers)
        self.assertNotIn(code, status.text)
        self.assertNotIn(phone, status.text)
        self.assertEqual(status.json()["pending"]["channel"], "sms")
        wrong = "000000" if code != "000000" else "111111"
        bad = self.call("POST", "/auth/phone-verification/verify", {"code": wrong}, headers)
        self.assertEqual((bad.status_code, bad.json()["message"]), (400, "CODE_INVALID"))
        ok = self.call("POST", "/auth/phone-verification/verify", {"code": code}, headers)
        self.assertEqual((ok.status_code, ok.json()["status"]), (200, "verified"))
        self.assertNotIn(phone, ok.text)
        me = self.call("GET", "/auth/phone-verification/status", None, headers).json()
        self.assertTrue(me["verified"])
        self.assertEqual(me["method"], "sms")
        again = self.call("POST", "/auth/phone-verification/verify", {"code": code}, headers)
        self.assertEqual(again.status_code, 400)

    def test_rate_limit_is_a_429_with_retry_after(self):
        _, headers = self.make()
        phone = "+9989" + uuid.uuid4().int.__str__()[:8]
        self.assertEqual(self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers).status_code, 200)
        again = self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers)
        self.assertEqual((again.status_code, again.json()["message"]), (429, "RESEND_COOLDOWN"))
        self.assertGreaterEqual(int(again.headers["Retry-After"]), 1)
        resend = self.call("POST", "/auth/phone-verification/resend", None, headers)
        self.assertEqual(resend.status_code, 429)

    def test_users_only_ever_see_their_own_state(self):
        _, a = self.make()
        _, b = self.make()
        phone = "+9989" + uuid.uuid4().int.__str__()[:8]
        self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, a)
        self.assertIsNone(self.call("GET", "/auth/phone-verification/status", None, b).json()["pending"])
        self.assertEqual(self.call("POST", "/auth/phone-verification/verify", {"code": "123456"}, b).json()["message"], "NO_PENDING_CHALLENGE")

    def test_webhook_secret(self):
        update = {"update_id": 1}
        url = "/telegram/verification-webhook"
        self.assertEqual(self.client.post(API + url, json=update).status_code, 403)  # no secret header
        self.assertEqual(self.client.post(API + url, json=update, headers={"X-Telegram-Bot-Api-Secret-Token": "nope"}).status_code, 403)
        ok = self.client.post(API + url, json=update, headers={"X-Telegram-Bot-Api-Secret-Token": "wh-secret"})
        self.assertEqual((ok.status_code, ok.json()), (200, {"ok": True}))
        from app.core.config import settings

        with patch.multiple(settings, TELEGRAM_WEBHOOK_SECRET=""):  # not configured -> the endpoint does not exist for the outside
            self.assertEqual(self.client.post(API + url, json=update, headers={"X-Telegram-Bot-Api-Secret-Token": ""}).status_code, 404)

    def test_webhook_completes_a_telegram_verification_end_to_end(self):
        from app.services.verification import telegram_bot

        sent = []
        with patch.object(telegram_bot.BotApi, "send_message", lambda self_, chat_id, text, reply_markup=None: sent.append((chat_id, text))):
            uid, headers = self.make()
            phone = "+9989" + uuid.uuid4().int.__str__()[:8]
            started = self.call("POST", "/auth/phone-verification/telegram/start", {"phone": phone}, headers).json()
            token = started["deep_link"].split("start=", 1)[1]
            hook = {"X-Telegram-Bot-Api-Secret-Token": "wh-secret"}
            tg = uuid.uuid4().int % 10**9 + 10**9
            chat = {"id": tg, "type": "private"}
            frm = {"id": tg, "is_bot": False, "first_name": "T"}
            self.client.post(API + "/telegram/verification-webhook", headers=hook, json={"message": {"from": frm, "chat": chat, "text": f"/start {token}"}})
            self.client.post(
                API + "/telegram/verification-webhook", headers=hook,
                json={"message": {"from": frm, "chat": chat, "contact": {"phone_number": phone.lstrip("+"), "first_name": "T", "user_id": tg}}},
            )
        me = self.call("GET", "/auth/phone-verification/status", None, headers).json()
        self.assertEqual((me["verified"], me["method"]), (True, "telegram"))
        self.assertEqual(len(sent), 2)

    def test_super_admin_can_read_and_configure(self):
        _, admin = self.make("SUPER_ADMIN")
        overview = self.call("GET", "/admin/phone-verification/overview", None, admin)
        self.assertEqual(overview.status_code, 200)
        self.assertNotIn("wh-secret", overview.text)
        saved = self.call("PUT", "/admin/phone-verification/settings", {"resend_cooldown_seconds": 75}, admin)
        self.assertEqual((saved.status_code, saved.json()["resend_cooldown_seconds"]), (200, 75))
        bad = self.call("PUT", "/admin/phone-verification/settings", {"resend_cooldown_seconds": 5}, admin)
        self.assertEqual((bad.status_code, bad.json()["message"]), (422, "SETTING_OUT_OF_RANGE"))
        self.assertEqual(self.call("GET", "/admin/phone-verification/audit", None, admin).status_code, 200)
        self.assertEqual(self.call("GET", "/admin/phone-verification/challenges", None, admin).status_code, 200)
        missing = self.call("POST", f"/admin/phone-verification/users/{uuid.uuid4()}/override", {"reason": "long enough reason"}, admin)
        self.assertEqual(missing.status_code, 404)

    def test_login_and_registration_endpoints_are_unchanged(self):
        email = f"pva-{uuid.uuid4().hex[:8]}@example.org"
        created = self.client.post(API + "/auth/register", json={"identifier": email, "password": "secret1", "full_name": "Compat Test"})
        self.assertEqual(created.status_code, 200, created.text)
        self.user_ids.append(uuid.UUID(created.json()["id"]))
        self.assertIsNone(created.json()["phone_verified_at"])
        login = self.client.post(API + "/auth/login", json={"identifier": email, "password": "secret1"})
        self.assertEqual(login.status_code, 200)
        me = self.client.get(API + "/users/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
        self.assertEqual(me.status_code, 200)
        self.assertIsNone(me.json()["phone_verified_at"])


if __name__ == "__main__":
    unittest.main()
