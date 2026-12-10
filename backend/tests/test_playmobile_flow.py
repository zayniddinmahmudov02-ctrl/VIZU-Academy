"""Play Mobile through the real verification service (PostgreSQL, VIZU_WB_TEST_DB_URL): acceptance, ambiguous outcomes, duplicate-OTP prevention,
known failures, cooldown / limits, expiry, the admin readiness view and the delivery-report rules. HTTP to Play Mobile is mocked: no network, no SMS."""

import json
import re
import unittest
from unittest.mock import MagicMock, patch

import requests

from tests.test_phone_verification_flow import PhoneVerificationBase
from tests.test_playmobile_provider import CFG, POST, resp

CALLBACK_SECRET = "cb-secret-0123456789abcdef"


class PlayMobileFlowBase(PhoneVerificationBase):
    def setUp(self):
        super().setUp()
        from app.core.config import settings
        from app.services.verification import providers

        self._pm = patch.multiple(settings, **{**CFG, "SMS_PROVIDER": "playmobile", "PLAYMOBILE_CALLBACK_SECRET": CALLBACK_SECRET})
        self._pm.start()
        providers.reset_cache()
        self.post = patch(POST)
        self.http = self.post.start()
        self.http.return_value = resp()

    def tearDown(self):
        self.post.stop()
        self._pm.stop()
        super().tearDown()

    def sent(self, index=-1):
        return json.loads(self.http.call_args_list[index].kwargs["data"].decode("utf-8"))["messages"][0]

    def code(self, index=-1) -> str:
        return re.search(r"\b(\d{6})\b", self.sent(index)["sms"]["content"]["text"]).group(1)


class TestAcceptedSend(PlayMobileFlowBase):
    def test_accepted_sms_stores_the_message_id_and_the_code_verifies(self):
        uid, phone = self.make_user(), self.phone()
        result = self.start(uid, "sms", phone)
        self.assertNotIn("delivery_uncertain", result)
        self.assertEqual(self.http.call_count, 1)
        (challenge,) = self.challenges(uid)
        self.assertEqual((challenge.status, challenge.failure_reason), ("pending", None))
        self.assertEqual(challenge.provider_reference, self.sent()["message-id"])
        self.assertIsNone(challenge.delivery_status)  # accepted is not delivered
        self.assertEqual(self.sent()["recipient"], phone.lstrip("+"))
        self.assertIn("VIZU Academy", self.sent()["sms"]["content"]["text"])
        self.assertEqual(self.verify(uid, self.code())["status"], "verified")  # OTP verification after SMS acceptance
        self.assertEqual(self.user(uid).phone_verified_number, phone)

    def test_wrong_code_is_refused_and_the_stored_value_is_only_a_hash(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        real = self.code()
        self.assertRaisesCode("CODE_INVALID", self.verify, uid, "000000" if real != "000000" else "111111")
        self.assertNotEqual(self.challenges(uid)[0].code_hash, real)

    def test_expired_code_is_refused_after_acceptance(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        code = self.code()
        self.age(uid, expire=True)
        self.assertRaisesCode("CODE_EXPIRED", self.verify, uid, code)

    def test_resend_cooldown_and_hourly_phone_limit_still_apply(self):
        uid, phone = self.make_user(), self.phone()
        self.start(uid, "sms", phone)
        self.assertRaisesCode("RESEND_COOLDOWN", self.start, uid, "sms", phone)
        self.assertEqual(self.http.call_count, 1)  # the refused attempt did not reach the provider
        others = [self.make_user() for _ in range(3)]
        phone2 = self.phone()
        for other in others[:3]:
            self.start(other, "sms", phone2)
        self.assertRaisesCode("RATE_LIMITED", self.start, self.make_user(), "sms", phone2)
        self.assertEqual(self.http.call_count, 4)


class TestAmbiguousOutcome(PlayMobileFlowBase):
    def test_read_timeout_keeps_the_challenge_pending_and_sends_once(self):
        uid, phone = self.make_user(), self.phone()
        self.http.side_effect = requests.ReadTimeout("slow")
        result = self.start(uid, "sms", phone)  # no error: the SMS may be on its way
        self.assertIs(result["delivery_uncertain"], True)
        self.assertEqual(self.http.call_count, 1)
        (challenge,) = self.challenges(uid)
        self.assertEqual((challenge.status, challenge.failure_reason), ("pending", "PROVIDER_TIMEOUT"))
        self.assertEqual(challenge.provider_reference, self.sent()["message-id"])
        # duplicate prevention: pressing "send again" right away is refused by the cooldown, the provider is not called a second time
        self.assertRaisesCode("RESEND_COOLDOWN", self.start, uid, "sms", phone)
        self.assertEqual(self.http.call_count, 1)
        # and the code that may arrive still works
        self.assertEqual(self.verify(uid, self.code())["status"], "verified")

    def test_server_error_and_unexpected_body_are_also_uncertain(self):
        for answer in (resp(502), resp(200, "<html>maintenance</html>")):
            self.http.reset_mock()
            self.http.side_effect = None
            self.http.return_value = answer
            uid = self.make_user()
            self.assertIs(self.start(uid, "sms", self.phone())["delivery_uncertain"], True)
            self.assertEqual(self.http.call_count, 1)
            self.assertEqual(self.challenges(uid)[0].status, "pending")

    def test_resend_after_the_cooldown_supersedes_the_uncertain_code(self):
        uid, phone = self.make_user(), self.phone()
        self.http.side_effect = requests.ReadTimeout("slow")
        self.start(uid, "sms", phone)
        first_id = self.sent()["message-id"]
        self.http.side_effect = None
        self.http.return_value = resp()
        self.age(uid, seconds=61)
        from app.services.verification import service

        self.run_service(service.resend, uid, self.ip)
        self.assertNotEqual(self.sent()["message-id"], first_id)  # a new submission has a new id
        self.assertEqual([c.status for c in self.challenges(uid)], ["superseded", "pending"])
        self.assertEqual(self.verify(uid, self.code())["status"], "verified")

    def test_audit_records_the_uncertain_send_without_number_or_code(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        uid = self.make_user()
        self.http.side_effect = requests.ReadTimeout("slow")
        self.start(uid, "sms", self.phone())
        with self.Session() as db:
            rows = db.scalars(select(AuditLog).where(AuditLog.target_user_id == uid, AuditLog.action == "phone_verification_send_uncertain")).all()
        self.assertEqual(len(rows), 1)
        self.assertNotIn(self.code(), rows[0].details or "")


class TestKnownFailures(PlayMobileFlowBase):
    def test_documented_rejection_fails_the_send_and_allows_an_immediate_retry(self):
        uid, phone = self.make_user(), self.phone()
        for body, reason in (({"error_code": "102", "error_description": "Account lock"}, "PROVIDER_ACCOUNT_LOCKED"), ({"error_code": "202"}, "PROVIDER_INVALID_RECIPIENT")):
            self.http.return_value = resp(400, "", body)
            self.assertRaisesCode("SMS_SEND_FAILED", self.start, uid, "sms", phone)
        failed = self.challenges(uid)
        self.assertEqual([(c.status, c.failure_reason) for c in failed], [("send_failed", "PROVIDER_ACCOUNT_LOCKED"), ("send_failed", "PROVIDER_INVALID_RECIPIENT")])
        self.http.return_value = resp()
        self.start(uid, "sms", phone)  # a known failure sent nothing: no wait
        self.assertEqual(self.verify(uid, self.code())["status"], "verified")

    def test_authentication_failure_and_malformed_error_body(self):
        uid, phone = self.make_user(), self.phone()
        self.http.return_value = resp(401)
        self.assertRaisesCode("SMS_SEND_FAILED", self.start, uid, "sms", phone)
        self.http.return_value = resp(400, "<html>")
        self.assertRaisesCode("SMS_SEND_FAILED", self.start, uid, "sms", phone)
        self.assertEqual([c.failure_reason for c in self.challenges(uid)], ["PROVIDER_AUTH", "PROVIDER_ERROR"])

    def test_non_uzbek_number_is_a_known_failure_without_a_request(self):
        uid = self.make_user()
        self.assertRaisesCode("SMS_SEND_FAILED", self.start, uid, "sms", "+4915112345678")
        self.http.assert_not_called()
        self.assertEqual(self.challenges(uid)[0].failure_reason, "PROVIDER_INVALID_RECIPIENT")

    def test_provider_unavailable_when_not_configured(self):
        from app.core.config import settings
        from app.services.verification import providers

        with patch.multiple(settings, PLAYMOBILE_API_PASSWORD=""):
            providers.reset_cache()
            self.assertRaisesCode("CHANNEL_UNAVAILABLE", self.start, self.make_user(), "sms", self.phone())
        self.http.assert_not_called()


class TestAdminView(PlayMobileFlowBase):
    def health(self):
        from app.services.verification import admin

        with self.Session() as db:
            return admin.provider_health(db)["sms"]

    def test_readiness_without_any_provider_request(self):
        sms = self.health()
        self.assertEqual((sms["provider"], sms["configured"], sms["ok"], sms["error"]), ("playmobile", True, True, None))
        self.assertEqual((sms["originator_configured"], sms["credentials_configured"], sms["credentials_checked"]), (True, True, False))
        self.assertEqual(sms["delivery_reports"], "callback")
        self.http.assert_not_called()
        self.assertNotIn("pä55", json.dumps(sms, default=str))

    def test_delivery_status_unavailable_without_the_callback_secret(self):
        from app.core.config import settings

        with patch.multiple(settings, PLAYMOBILE_CALLBACK_SECRET=""):
            self.assertEqual(self.health()["delivery_reports"], "unavailable")

    def test_not_ready_reason_is_shown_for_the_selected_provider(self):
        from app.core.config import settings
        from app.services.verification import providers

        with patch.multiple(settings, PLAYMOBILE_ORIGINATOR=""):
            providers.reset_cache()
            sms = self.health()
        self.assertEqual((sms["configured"], sms["ok"], sms["error"], sms["originator_configured"]), (False, False, "ORIGINATOR_MISSING", False))

    def test_last_success_and_last_sanitized_error(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        self.http.return_value = resp(400, "", {"error_code": "102", "error_description": "Account lock"})
        self.assertRaisesCode("SMS_SEND_FAILED", self.start, self.make_user(), "sms", self.phone())
        sms = self.health()
        self.assertIsNotNone(sms["last_accepted_at"])
        self.assertEqual(sms["last_error"], "PROVIDER_ACCOUNT_LOCKED")
        self.assertIsNotNone(sms["last_error_at"])

    def test_refresh_delivery_does_not_call_a_provider_that_has_no_query_endpoint(self):
        from app.services.verification import admin

        self.start(self.make_user(), "sms", self.phone())
        with self.Session() as db:
            result = admin.refresh_delivery(db)
        self.assertEqual(result, {"checked": 0, "provider_errors": 0, "mode": "callback"})
        self.assertEqual(self.http.call_count, 1)  # only the send

    def test_telegram_health_is_independent_of_the_sms_provider(self):
        from app.core.config import settings
        from app.services.verification import admin

        with patch.multiple(settings, PLAYMOBILE_API_PASSWORD=""), patch.object(admin, "_telegram_health", return_value={"ok": True, "configured": True}):
            from app.services.verification import providers

            providers.reset_cache()
            with self.Session() as db:
                out = admin.provider_health(db)
        self.assertFalse(out["sms"]["ok"])
        self.assertTrue(out["telegram"]["ok"])


class TestDeliveryReports(PlayMobileFlowBase):
    def report(self, message_id, status, **extra):
        from app.services.verification import delivery

        with self.Session() as db:
            return delivery.apply_reports(db, [{"message-id": message_id, "channel": "sms", "status": status, "status-date": "2026-12-11 10:00", "description": "x", **extra}])

    def started(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        return uid, self.sent()["message-id"]

    def test_delivered_is_recorded_and_a_replay_changes_nothing(self):
        uid, mid = self.started()
        self.assertEqual(self.report(mid, "Delivered")["applied"], 1)
        first = self.challenges(uid)[0]
        self.assertEqual(first.delivery_status, "delivered")
        again = self.report(mid, "Delivered")
        self.assertEqual((again["applied"], again["ignored"]), (0, 1))
        self.assertEqual(self.challenges(uid)[0].delivery_checked_at, first.delivery_checked_at)

    def test_status_only_moves_forward(self):
        uid, mid = self.started()
        self.report(mid, "Transmitted")
        self.assertEqual(self.challenges(uid)[0].delivery_status, "pending")
        self.report(mid, "Delivered")
        self.report(mid, "Transmitted")  # a late older report
        self.report(mid, "NotDelivered")  # a final state is never overwritten
        self.assertEqual(self.challenges(uid)[0].delivery_status, "delivered")

    def test_failed_states_map_to_failed(self):
        for status in ("NotDelivered", "Rejected", "Failed", "Expired"):
            uid, mid = self.started()
            self.report(mid, status)
            self.assertEqual(self.challenges(uid)[0].delivery_status, "failed", status)

    def test_unknown_message_ids_and_unknown_statuses_are_ignored(self):
        uid, mid = self.started()
        self.assertEqual(self.report("vz" + "0" * 32, "Delivered")["applied"], 0)
        self.assertEqual(self.report("not-our-id", "Delivered")["applied"], 0)
        self.assertEqual(self.report(mid, "SomethingNew")["applied"], 0)
        self.assertEqual(self.report(None, "Delivered")["applied"], 0)
        self.assertIsNone(self.challenges(uid)[0].delivery_status)

    def test_a_report_never_verifies_or_cancels_anything(self):
        uid, mid = self.started()
        self.report(mid, "Failed")
        (challenge,) = self.challenges(uid)
        self.assertEqual(challenge.status, "pending")
        self.assertIsNone(self.user(uid).phone_verified_number)
        self.assertEqual(self.verify(uid, self.code())["status"], "verified")

    def test_an_uncertain_send_can_still_get_its_report(self):
        uid = self.make_user()
        self.http.side_effect = requests.ReadTimeout("slow")
        self.start(uid, "sms", self.phone())
        self.assertEqual(self.report(self.sent()["message-id"], "Delivered")["applied"], 1)

    def test_garbage_input_does_not_raise(self):
        from app.services.verification import delivery

        with self.Session() as db:
            for items in (None, "x", {}, [1, "a", None, []], [{"message-id": 5, "status": 6}]):
                result = delivery.apply_reports(db, items)
                self.assertEqual(result["applied"], 0)
            self.assertEqual(delivery.apply_reports(db, [{"status": "Delivered"}] * 500)["received"], delivery.MAX_REPORTS)


if __name__ == "__main__":
    unittest.main()
