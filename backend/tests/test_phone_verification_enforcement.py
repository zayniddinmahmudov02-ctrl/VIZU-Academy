"""Mandatory phone verification, enforced in the backend (api/dependencies/auth.py + services/verification/enforcement.py), over HTTP.

Covers: login / registration / Telegram WebApp login of unverified and verified accounts, every role blocked on student / wallet / teacher /
admin / video endpoints with the structured 403, the few endpoints an unverified account may use, refresh tokens, the full SMS flow that
unlocks the account, phone change, duplicate numbers, provider failures, admin override + its append-only record, admin lists / health /
limits. PostgreSQL (VIZU_WB_TEST_DB_URL) + httpx; SMS = mock outbox, Telegram calls are patched: no network, no real message."""

import hashlib
import hmac
import json
import os
import re
import time
import unittest
import uuid
from unittest.mock import patch
from urllib.parse import urlencode

from tests.phone_enforcement import enforced

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
try:
    import httpx  # noqa: F401

    HAVE_HTTPX = True
except ImportError:  # the server has no httpx; these tests only run locally
    HAVE_HTTPX = False

API = "/api/v1"
PASSWORD = "secret-pass-1"
BOT_TOKEN = "123456:FAKE-BOT-TOKEN-FOR-TESTS-ONLY"
# one representative endpoint per area; the 403 is decided before the handler runs, so ids may be dummies
BLOCKED = (
    ("GET", "/lms/levels"),  # student course access
    ("GET", "/wallet"),  # wallet
    ("GET", "/notifications/unread-count"),
    ("GET", "/teacher/exams/overview"),  # teacher panel
    ("GET", "/admin/users"),  # admin panel
    ("GET", "/video-invitations/rooms"),  # live video lessons
)


def _phone() -> str:
    return "+9989" + str(uuid.uuid4().int)[:8]


@unittest.skipUnless(DB_URL and HAVE_HTTPX, "integration test: needs VIZU_WB_TEST_DB_URL and httpx")
class TestPhoneVerificationEnforcement(unittest.TestCase):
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
            db.execute(delete(AuthRateLimitEvent).where(AuthRateLimitEvent.action.in_(("pv_start", "pv_limited", "register", "login_failed"))))
            db.execute(delete(AppSetting).where(AppSetting.key == "phone_verification"))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.commit()

    def setUp(self):
        from app.core.config import settings
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        self._enforce = enforced(True)
        self._enforce.__enter__()
        self._patch = patch.multiple(
            settings, SMS_PROVIDER="mock", APP_ENV="test", TELEGRAM_BOT_TOKEN=BOT_TOKEN, TELEGRAM_VERIFICATION_BOT_TOKEN="",
            TELEGRAM_BOT_USERNAME="vizu_test_bot", TELEGRAM_WEBHOOK_SECRET="wh-secret",
        )
        self._patch.start()
        providers.reset_cache()
        MockSmsProvider.reset()
        self._clear_settings()

    def tearDown(self):
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        self._patch.stop()
        self._enforce.__exit__(None, None, None)
        providers.reset_cache()
        MockSmsProvider.reset()
        self._clear_settings()

    def _clear_settings(self):
        from sqlalchemy import delete

        from app.models.app_setting import AppSetting
        from app.models.auth_rate_limit_event import AuthRateLimitEvent

        with self.Session() as db:
            db.execute(delete(AppSetting).where(AppSetting.key == "phone_verification"))
            db.execute(delete(AuthRateLimitEvent).where(AuthRateLimitEvent.action.in_(("pv_start", "pv_limited"))))
            db.commit()

    # ------------------------------------------------------------------ helpers

    def make(self, role="STUDENT", verified=False, phone=None, login_phone=None):
        """-> (user id, email, auth headers). A real password hash so POST /auth/login works."""
        from app.core.security import hash_password
        from app.core.security.jwt import create_user_token
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        email = f"pve-{tag}@vizu-statistics.org.uz"
        number = phone or (_phone() if verified else None)
        with self.Session() as db:
            user = User(email=email, username=f"pve_{tag}", password_hash=hash_password(PASSWORD), is_active=True, is_verified=True,
                        is_superuser=False, role=role, is_banned=False, preferred_language="uz", phone_number=number, login_phone=login_phone)
            if verified:
                from datetime import datetime, timezone

                user.phone_verified_number = number
                user.phone_verified_at = datetime.now(timezone.utc)
                user.phone_verification_method = "sms"
            db.add(user)
            db.commit()
            self.user_ids.append(user.id)
            return user.id, email, {"Authorization": f"Bearer {create_user_token(user)}"}

    def call(self, method, path, body=None, headers=None):
        return self.client.request(method, API + path, json=body, headers=headers or {})

    def login(self, email):
        res = self.client.post(API + "/auth/login", json={"identifier": email, "password": PASSWORD})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json(), {"Authorization": f"Bearer {res.json()['access_token']}"}

    def assertBlocked(self, response, msg=""):
        self.assertEqual(response.status_code, 403, f"{msg} {response.text}")
        body = response.json()
        self.assertEqual(body["message"], "PHONE_VERIFICATION_REQUIRED", msg)
        self.assertEqual((body["code"], body["action"], body["verify_url"]), ("PHONE_VERIFICATION_REQUIRED", "VERIFY_PHONE", "/verify-phone"), msg)
        self.assertEqual(response.headers.get("X-Verification-Required"), "phone")

    def verify_by_sms(self, headers, phone):
        from app.services.verification.providers.mock import MockSmsProvider

        started = self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers)
        self.assertEqual(started.status_code, 200, started.text)
        code = re.search(r"\b(\d{6})\b", MockSmsProvider.outbox[-1][1]).group(1)
        return self.call("POST", "/auth/phone-verification/verify", {"code": code}, headers)

    # ------------------------------------------------------------------ 1-2 login

    def test_existing_unverified_user_logs_in_but_is_flagged_and_limited(self):
        _, email, _ = self.make(phone=_phone())
        token, headers = self.login(email)
        self.assertEqual((token["phone_verified"], token["phone_verification_required"]), (False, True))
        me = self.call("GET", "/users/me", None, headers)
        self.assertEqual(me.status_code, 200)
        self.assertIsNone(me.json()["phone_verified_at"])
        for method, path in BLOCKED:
            self.assertBlocked(self.call(method, path, None, headers), path)

    def test_existing_verified_user_logs_in_and_keeps_normal_access(self):
        _, email, _ = self.make(verified=True)
        token, headers = self.login(email)
        self.assertEqual((token["phone_verified"], token["phone_verification_required"]), (True, False))
        self.assertEqual(self.call("GET", "/notifications/unread-count", None, headers).status_code, 200)
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 200)
        self.assertEqual(self.call("GET", "/users/me", None, headers).status_code, 200)

    def test_every_role_is_blocked_while_unverified_and_released_after_verification(self):
        for role in ("STUDENT", "TEACHER", "ADMIN", "SUPER_ADMIN", "CONTENT_MANAGER", "PAYMENT_MANAGER", "SUPPORT"):
            _, _, headers = self.make(role)
            for method, path in BLOCKED:
                self.assertBlocked(self.call(method, path, None, headers), f"{role} {path}")
        # the panel gates are not a way around it either: a verified teacher / admin reaches them
        _, _, teacher = self.make("TEACHER", verified=True)
        self.assertNotEqual(self.call("GET", "/teacher/exams/overview", None, teacher).status_code, 403)
        _, _, admin = self.make("SUPER_ADMIN", verified=True)
        self.assertEqual(self.call("GET", "/admin/users", None, admin).status_code, 200)

    def test_ban_and_inactive_are_still_401_for_unverified_accounts(self):
        from app.models.user import User

        uid, _, headers = self.make()
        with self.Session() as db:
            db.get(User, uid).is_banned = True
            db.commit()
        self.assertEqual(self.call("GET", "/users/me", None, headers).status_code, 401)
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 401)

    # ------------------------------------------------------------------ allowed endpoints, refresh, logout

    def test_unverified_account_may_use_only_the_verification_session_and_profile_read_endpoints(self):
        _, email, _ = self.make()
        token, headers = self.login(email)
        self.assertEqual(self.call("GET", "/auth/phone-verification/status", None, headers).status_code, 200)
        self.assertEqual(self.call("PUT", "/users/me/language", {"language": "de"}, headers).status_code, 200)
        self.assertBlocked(self.call("PUT", "/users/me", {"first_name": "X"}, headers))
        self.assertBlocked(self.call("PUT", "/users/me/password", {"current_password": PASSWORD, "new_password": "other-pass-2"}, headers))
        out = self.client.post(API + "/auth/logout", json={"refresh_token": token["refresh_token"]})
        self.assertEqual(out.status_code, 200)
        self.assertEqual(self.call("GET", "/users/me", None, headers).status_code, 401)  # the session is really over

    def test_refresh_keeps_the_restriction_and_a_verified_account_gets_full_tokens(self):
        _, email, _ = self.make()
        token, headers = self.login(email)
        refreshed = self.client.post(API + "/auth/refresh", json={"refresh_token": token["refresh_token"]})
        self.assertEqual(refreshed.status_code, 200)
        self.assertTrue(refreshed.json()["phone_verification_required"])
        new_headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
        self.assertBlocked(self.call("GET", "/wallet", None, new_headers))
        # verify with the refreshed session; the very same access token is released at once (the check reads the account, not a token claim)
        self.assertEqual(self.verify_by_sms(new_headers, _phone()).status_code, 200)
        self.assertEqual(self.call("GET", "/wallet", None, new_headers).status_code, 200)
        again = self.client.post(API + "/auth/refresh", json={"refresh_token": refreshed.json()["refresh_token"]})
        self.assertEqual((again.json()["phone_verified"], again.json()["phone_verification_required"]), (True, False))

    def test_public_routes_treat_an_unverified_account_like_an_anonymous_visitor(self):
        _, _, headers = self.make()
        self.assertEqual(self.call("GET", "/exam-providers", None, headers).status_code, 200)
        self.assertEqual(self.call("GET", "/health", None, headers).status_code, 200)

    # ------------------------------------------------------------------ registration

    def test_registration_requires_a_phone_number_and_leads_to_verification(self):
        email = f"pve-{uuid.uuid4().hex[:8]}@example.org"
        base = {"identifier": email, "password": PASSWORD, "full_name": "New Student"}
        missing = self.client.post(API + "/auth/register", json=base)
        self.assertEqual((missing.status_code, missing.json()["message"]), (422, "PHONE_REQUIRED"))
        bad = self.client.post(API + "/auth/register", json={**base, "phone_number": "12"})
        self.assertEqual((bad.status_code, bad.json()["message"]), (422, "PHONE_INVALID"))
        phone = _phone()
        created = self.client.post(API + "/auth/register", json={**base, "phone_number": phone})
        self.assertEqual(created.status_code, 200, created.text)
        self.user_ids.append(uuid.UUID(created.json()["id"]))
        self.assertEqual(created.json()["phone_number"], phone)
        self.assertIsNone(created.json()["phone_verified_at"])
        token, headers = self.login(email)
        self.assertTrue(token["phone_verification_required"])
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        done = self.verify_by_sms(headers, phone)
        self.assertEqual((done.status_code, done.json()["status"]), (200, "verified"))
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 200)

    def test_phone_number_registration_verifies_the_login_number(self):
        phone = _phone()
        created = self.client.post(API + "/auth/register", json={"identifier": phone, "password": PASSWORD, "full_name": "Phone Student"})
        self.assertEqual(created.status_code, 200, created.text)
        self.user_ids.append(uuid.UUID(created.json()["id"]))
        login = self.client.post(API + "/auth/login", json={"identifier": phone, "password": PASSWORD})
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        other = self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, headers)
        self.assertEqual((other.status_code, other.json()["message"]), (422, "PHONE_MISMATCH_LOGIN"))
        self.assertEqual(self.verify_by_sms(headers, phone).status_code, 200)

    def test_registration_without_enforcement_keeps_the_old_behaviour(self):
        email = f"pve-{uuid.uuid4().hex[:8]}@example.org"
        with enforced(False):
            res = self.client.post(API + "/auth/register", json={"identifier": email, "password": PASSWORD, "full_name": "Old Flow"})
        self.assertEqual(res.status_code, 200, res.text)
        self.user_ids.append(uuid.UUID(res.json()["id"]))

    def test_telegram_webapp_login_creates_an_account_that_must_verify_a_phone(self):
        tg_id = uuid.uuid4().int % 10**9 + 10**9
        fields = {"auth_date": str(int(time.time())), "query_id": "abc", "user": json.dumps({"id": tg_id, "first_name": "Tg", "username": f"tg{tg_id}"})}
        check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        init_data = urlencode({**fields, "hash": hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()})
        res = self.client.post(API + "/auth/telegram", json={"init_data": init_data})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual((res.json()["phone_verified"], res.json()["phone_verification_required"]), (False, True))
        headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
        me = self.call("GET", "/users/me", None, headers).json()
        self.user_ids.append(uuid.UUID(me["id"]))
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        self.assertEqual(self.verify_by_sms(headers, _phone()).status_code, 200)  # no phone yet: enters one
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 200)

    # ------------------------------------------------------------------ verification rules under enforcement

    def test_user_without_a_phone_and_user_with_an_unverified_phone_can_confirm_or_replace_it(self):
        existing = _phone()
        _, _, with_phone = self.make(phone=existing)
        status = self.call("GET", "/auth/phone-verification/status", None, with_phone).json()
        self.assertEqual(status["channels"], ["telegram", "sms"] if "telegram" in status["channels"] else ["sms"])
        self.assertEqual(self.verify_by_sms(with_phone, existing).status_code, 200)  # confirm the number on file
        _, _, other = self.make(phone=_phone())
        self.assertEqual(self.verify_by_sms(other, _phone()).status_code, 200)  # replace it with a different one (e-mail account)

    def test_incorrect_expired_and_reused_codes_keep_the_account_blocked(self):
        from sqlalchemy import update

        from app.models.phone_verification_challenge import PhoneVerificationChallenge as C
        from app.services.verification.providers.mock import MockSmsProvider

        uid, _, headers = self.make()
        phone = _phone()
        self.assertEqual(self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers).status_code, 200)
        code = re.search(r"\b(\d{6})\b", MockSmsProvider.outbox[-1][1]).group(1)
        wrong = "000000" if code != "000000" else "111111"
        self.assertEqual(self.call("POST", "/auth/phone-verification/verify", {"code": wrong}, headers).json()["message"], "CODE_INVALID")
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        # expired
        with self.Session() as db:
            db.execute(update(C).where(C.user_id == uid).values(expires_at=C.created_at))
            db.commit()
        self.assertEqual(self.call("POST", "/auth/phone-verification/verify", {"code": code}, headers).json()["message"], "CODE_EXPIRED")
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        # a code works once, then it is gone (replay)
        _, _, fresh = self.make()
        first = self.verify_by_sms(fresh, _phone())
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.call("POST", "/auth/phone-verification/verify", {"code": "123456"}, fresh).status_code, 400)

    def test_five_wrong_codes_kill_the_challenge_and_the_attempt_limit_is_configurable(self):
        _, _, headers = self.make()
        self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, headers)
        answers = [self.call("POST", "/auth/phone-verification/verify", {"code": "000000"}, headers) for _ in range(5)]
        self.assertEqual([a.status_code for a in answers], [400, 400, 400, 400, 429])
        self.assertEqual(answers[-1].json()["message"], "TOO_MANY_ATTEMPTS")
        _, _, tighter = self.make()
        _, _, admin = self.make("SUPER_ADMIN", verified=True)
        self.assertEqual(self.call("PUT", "/admin/phone-verification/settings", {"max_attempts": 3}, admin).status_code, 200)
        self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, tighter)
        three = [self.call("POST", "/auth/phone-verification/verify", {"code": "000000"}, tighter).status_code for _ in range(3)]
        self.assertEqual(three, [400, 400, 429])

    def test_resend_cooldown_and_the_hourly_sms_limit_per_phone(self):
        _, _, headers = self.make()
        phone = _phone()
        self.assertEqual(self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers).status_code, 200)
        cooling = self.call("POST", "/auth/phone-verification/resend", None, headers)
        self.assertEqual((cooling.status_code, cooling.json()["message"]), (429, "RESEND_COOLDOWN"))
        self.assertGreaterEqual(int(cooling.headers["Retry-After"]), 1)
        # three different accounts ask for the same number: the 4th SMS inside the hour is refused (nobody can drain the SMS credit on one number)
        results = []
        for _ in range(3):
            _, _, other = self.make()
            results.append(self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, other))
        self.assertEqual([r.status_code for r in results], [200, 200, 429])
        self.assertEqual(results[-1].json()["message"], "RATE_LIMITED")

    def test_a_number_verified_by_one_account_cannot_be_verified_by_another(self):
        phone = _phone()
        _, _, first = self.make()
        self.assertEqual(self.verify_by_sms(first, phone).status_code, 200)
        _, _, second = self.make()
        taken = self.verify_by_sms(second, phone)
        self.assertEqual((taken.status_code, taken.json()["message"]), (409, "PHONE_ALREADY_VERIFIED"))
        self.assertBlocked(self.call("GET", "/wallet", None, second))
        self.assertEqual(self.call("GET", "/wallet", None, first).status_code, 200)

    def test_changing_the_phone_number_requires_a_new_verification(self):
        phone = _phone()
        _, _, headers = self.make(verified=True, phone=phone)
        self.assertEqual(self.call("PUT", "/users/me", {"phone_number": phone}, headers).status_code, 200)  # same number: still verified
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 200)
        changed = self.call("PUT", "/users/me", {"phone_number": _phone()}, headers)
        self.assertEqual(changed.status_code, 200)
        self.assertIsNone(changed.json()["phone_verified_at"])
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        self.assertEqual(self.verify_by_sms(headers, changed.json()["phone_number"]).status_code, 200)
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 200)

    def test_provider_failures_never_unlock_an_account_and_are_reported(self):
        from app.core.config import settings
        from app.services.verification import providers
        from app.services.verification.providers.mock import MockSmsProvider

        _, _, headers = self.make()
        for mode, code in (("fail", "SMS_SEND_FAILED"), ("timeout", "SMS_SEND_FAILED"), ("auth", "SMS_SEND_FAILED")):
            MockSmsProvider.mode = mode
            res = self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, headers)
            self.assertEqual((res.status_code, res.json()["message"]), (502, code))
            self.assertNotIn("PROVIDER", res.text)  # no internal provider detail for the user
            self._clear_settings()
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        with patch.multiple(settings, SMS_PROVIDER="", TELEGRAM_WEBHOOK_SECRET=""):
            providers.reset_cache()
            status = self.call("GET", "/auth/phone-verification/status", None, headers).json()
            self.assertEqual((status["channels"], status["verified"]), ([], False))
            res = self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, headers)
            self.assertEqual((res.status_code, res.json()["message"]), (409, "CHANNEL_UNAVAILABLE"))
        providers.reset_cache()

    # ------------------------------------------------------------------ admin

    def test_admin_override_needs_a_reason_leaves_an_append_only_record_and_unlocks_the_user(self):
        from sqlalchemy import text

        _, _, admin = self.make("SUPER_ADMIN", verified=True)
        _, _, support = self.make("SUPPORT", verified=True)
        uid, _, headers = self.make(phone=_phone())
        path = f"/admin/phone-verification/users/{uid}/override"
        self.assertEqual(self.call("POST", path, {"reason": "phone call at the office"}, support).status_code, 403)
        self.assertEqual(self.call("POST", path, {"reason": "short"}, admin).json()["message"], "REASON_REQUIRED")
        self.assertBlocked(self.call("GET", "/wallet", None, headers))
        done = self.call("POST", path, {"reason": "verified by phone call at the office"}, admin)
        self.assertEqual((done.status_code, done.json()["method"]), (200, "admin_override"))
        self.assertEqual(self.call("GET", "/wallet", None, headers).status_code, 200)
        records = self.call("GET", "/admin/phone-verification/overrides", None, admin).json()
        mine = [r for r in records if r["user_id"] == str(uid)]
        self.assertEqual(len(mine), 1)
        self.assertIn("phone call", mine[0]["reason"])
        self.assertRegex(mine[0]["phone_masked"], r"^\+998\*+\d{2}$")  # masked, never the full number
        audit = self.call("GET", "/admin/phone-verification/audit", None, admin).json()
        self.assertTrue(any(a["action"] == "phone_verification_override" and a["target_user_id"] == str(uid) for a in audit))
        # the record cannot be changed or erased, not even with SQL
        for statement in ("UPDATE phone_verification_overrides SET reason = 'x'", "DELETE FROM phone_verification_overrides", "TRUNCATE phone_verification_overrides"):
            with self.Session() as db:
                with self.assertRaises(Exception) as ctx:
                    db.execute(text(statement))
                    db.commit()
                self.assertIn("append-only", str(ctx.exception))

    def test_admin_lists_filters_health_and_limits(self):
        _, _, admin = self.make("SUPER_ADMIN", verified=True)
        _, _, student = self.make("STUDENT", verified=True)
        verified_phone = _phone()
        uid_v, _, _ = self.make(verified=True, phone=verified_phone)
        uid_u, _, _ = self.make(phone=_phone())
        for status, expected, unexpected in (("verified", uid_v, uid_u), ("unverified", uid_u, uid_v)):
            res = self.call("GET", f"/admin/phone-verification/users?status={status}&limit=100", None, admin)
            self.assertEqual(res.status_code, 200)
            ids = {i["id"] for i in res.json()["items"]}
            self.assertIn(str(expected), ids)
            self.assertNotIn(str(unexpected), ids)
            self.assertNotIn(verified_phone, res.text)  # masked only
        found = self.call("GET", f"/admin/phone-verification/users?q={verified_phone[-6:]}", None, admin).json()
        self.assertIn(str(uid_v), {i["id"] for i in found["items"]})
        self.assertEqual(self.call("GET", "/admin/phone-verification/users?status=bogus", None, admin).status_code, 422)
        self.assertEqual(self.call("GET", "/admin/phone-verification/users", None, student).status_code, 403)
        health = self.call("GET", "/admin/phone-verification/health", None, admin)
        self.assertEqual(health.status_code, 200)
        body = health.json()
        self.assertTrue(body["sms"]["ok"] and body["sms"]["configured"])
        self.assertNotIn(BOT_TOKEN, health.text)
        self.assertNotIn("wh-secret", health.text)
        overview = self.call("GET", "/admin/phone-verification/overview", None, admin).json()
        self.assertTrue(overview["enforcement_enabled"])
        self.assertGreaterEqual(overview["verified_total"], 2)
        # limits are tunable only inside fixed ranges
        for field, bad in (("max_attempts", 2), ("max_attempts", 11), ("max_sms_per_phone_per_hour", 0), ("max_sms_per_phone_per_hour", 6), ("max_starts_per_ip_per_hour", 51)):
            res = self.call("PUT", "/admin/phone-verification/settings", {field: bad}, admin)
            self.assertIn(res.status_code, (422,), (field, bad))
        ok = self.call("PUT", "/admin/phone-verification/settings", {"max_sms_per_phone_per_hour": 2}, admin)
        self.assertEqual((ok.status_code, ok.json()["max_sms_per_phone_per_hour"]), (200, 2))

    def test_failed_deliveries_and_attempts_can_be_reviewed(self):
        from app.services.verification.providers.mock import MockSmsProvider

        _, _, admin = self.make("SUPER_ADMIN", verified=True)
        _, _, headers = self.make()
        MockSmsProvider.mode = "fail"
        self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, headers)
        MockSmsProvider.mode = "ok"
        problems = self.call("GET", "/admin/phone-verification/challenges?only_problems=true", None, admin).json()
        self.assertTrue(any(c["status"] == "send_failed" and c["failure_reason"] == "PROVIDER_REJECTED" for c in problems))
        self.assertTrue(all(c["status"] in ("failed", "send_failed", "expired") for c in problems))
        _, _, other = self.make()
        self.call("POST", "/auth/phone-verification/sms/start", {"phone": _phone()}, other)
        MockSmsProvider.delivery = "delivered"
        refreshed = self.call("POST", "/admin/phone-verification/delivery/refresh", None, admin)
        self.assertEqual(refreshed.status_code, 200)
        self.assertGreaterEqual(refreshed.json()["checked"], 1)
        listed = self.call("GET", "/admin/phone-verification/challenges?status=pending", None, admin).json()
        self.assertTrue(any(c["delivery_status"] == "delivered" for c in listed))

    def test_the_otp_and_secrets_are_never_logged_or_returned(self):
        from app.services.verification.providers.mock import MockSmsProvider

        _, _, headers = self.make()
        phone = _phone()
        with self.assertLogs(level="DEBUG") as logs:
            import logging

            logging.getLogger("app").debug("probe")  # keeps assertLogs from failing when nothing else logs
            res = self.call("POST", "/auth/phone-verification/sms/start", {"phone": phone}, headers)
        code = re.search(r"\b(\d{6})\b", MockSmsProvider.outbox[-1][1]).group(1)
        self.assertNotIn(code, res.text)
        joined = "\n".join(logs.output)
        self.assertNotIn(code, joined)
        self.assertNotIn(phone, joined)
        self.assertNotIn(BOT_TOKEN, joined)


if __name__ == "__main__":
    unittest.main()
