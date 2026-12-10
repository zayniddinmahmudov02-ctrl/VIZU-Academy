"""Play Mobile delivery-report endpoint over HTTP (POST|PUT /sms/playmobile/{secret}/status, both mounts): the secret path segment, the optional
IP allow-list, body limits, forged and replayed reports. PostgreSQL (VIZU_WB_TEST_DB_URL) + httpx; the provider is mocked."""

import json
import unittest
from unittest.mock import patch

from tests.test_playmobile_flow import CALLBACK_SECRET, PlayMobileFlowBase

try:
    import httpx  # noqa: F401

    HAVE_HTTPX = True
except ImportError:
    HAVE_HTTPX = False


@unittest.skipUnless(HAVE_HTTPX, "needs httpx (not installed on the server)")
class TestPlayMobileCallback(PlayMobileFlowBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from fastapi.testclient import TestClient

        from app.main import app

        cls.client = TestClient(app)

    def url(self, secret=CALLBACK_SECRET, prefix="/api/v1"):
        return f"{prefix}/sms/playmobile/{secret}/status"

    def started(self):
        uid = self.make_user()
        self.start(uid, "sms", self.phone())
        return uid, self.sent()["message-id"]

    def body(self, message_id, status="Delivered"):
        return {"messages": [{"message-id": message_id, "channel": "sms", "status": status, "status-date": "2026-12-11 10:00", "description": ""}]}

    def test_valid_report_is_applied_on_both_mounts_and_needs_no_login(self):
        for prefix in ("/api/v1", ""):
            uid, mid = self.started()
            response = self.client.post(self.url(prefix=prefix), json=self.body(mid))
            self.assertEqual(response.status_code, 200, prefix)
            self.assertEqual(response.json(), {"ok": True, "received": 1, "applied": 1, "ignored": 0})
            self.assertEqual(self.challenges(uid)[0].delivery_status, "delivered")

    def test_put_is_accepted_too_and_other_methods_are_not(self):
        uid, mid = self.started()
        self.assertEqual(self.client.put(self.url(), json=self.body(mid)).status_code, 200)
        self.assertEqual(self.client.get(self.url()).status_code, 405)
        self.assertEqual(self.client.delete(self.url()).status_code, 405)

    def test_replay_is_idempotent(self):
        uid, mid = self.started()
        self.client.post(self.url(), json=self.body(mid))
        again = self.client.post(self.url(), json=self.body(mid))
        self.assertEqual((again.status_code, again.json()["applied"], again.json()["ignored"]), (200, 0, 1))
        late = self.client.post(self.url(), json=self.body(mid, "NotDelivered"))
        self.assertEqual(late.json()["applied"], 0)
        self.assertEqual(self.challenges(uid)[0].delivery_status, "delivered")

    def test_wrong_secret_is_a_404_and_changes_nothing(self):
        uid, mid = self.started()
        for secret in ("wrong", CALLBACK_SECRET[:-1], CALLBACK_SECRET + "x", "x" * 400):
            response = self.client.post(self.url(secret), json=self.body(mid))
            self.assertEqual(response.status_code, 404, secret[:12])
        self.assertIsNone(self.challenges(uid)[0].delivery_status)

    def test_not_configured_means_the_endpoint_does_not_exist(self):
        from app.core.config import settings

        uid, mid = self.started()
        with patch.multiple(settings, PLAYMOBILE_CALLBACK_SECRET=""):
            for secret in ("", "anything", CALLBACK_SECRET):
                if secret:
                    self.assertEqual(self.client.post(self.url(secret), json=self.body(mid)).status_code, 404)
        self.assertIsNone(self.challenges(uid)[0].delivery_status)

    def test_ip_allow_list_when_configured(self):
        from app.core.config import settings

        uid, mid = self.started()
        with patch.multiple(settings, PLAYMOBILE_CALLBACK_IPS="203.0.113.5, 203.0.113.6"):
            with patch("app.api.auth.sms_callback.client_ip", return_value="198.51.100.9"):
                self.assertEqual(self.client.post(self.url(), json=self.body(mid)).status_code, 404)
            self.assertIsNone(self.challenges(uid)[0].delivery_status)
            with patch("app.api.auth.sms_callback.client_ip", return_value="203.0.113.6"):
                self.assertEqual(self.client.post(self.url(), json=self.body(mid)).status_code, 200)
        self.assertEqual(self.challenges(uid)[0].delivery_status, "delivered")

    def test_forged_ids_and_garbage_are_ignored_not_trusted(self):
        uid, mid = self.started()
        forged = self.client.post(self.url(), json=self.body("vz" + "a" * 32))
        self.assertEqual((forged.status_code, forged.json()["applied"]), (200, 0))
        for payload in ({"messages": "x"}, {"messages": [None, 5, {"status": "Delivered"}]}, {}):
            self.assertEqual(self.client.post(self.url(), json=payload).json()["applied"], 0)
        self.assertIsNone(self.challenges(uid)[0].delivery_status)

    def test_malformed_and_oversized_bodies(self):
        self.assertEqual(self.client.post(self.url(), content=b"not json", headers={"Content-Type": "application/json"}).status_code, 422)
        self.assertEqual(self.client.post(self.url(), content=b"\xff\xfe", headers={"Content-Type": "application/json"}).status_code, 422)
        self.assertEqual(self.client.post(self.url(), content=b"[1,2]", headers={"Content-Type": "application/json"}).status_code, 422)
        big = json.dumps({"messages": [], "pad": "x" * (70 * 1024)}).encode()
        self.assertEqual(self.client.post(self.url(), content=big, headers={"Content-Type": "application/json"}).status_code, 413)

    def test_bulk_report_with_several_messages(self):
        a = self.started()
        b = self.started()
        payload = {"messages": [{"message-id": a[1], "status": "Delivered"}, {"message-id": b[1], "status": "Rejected"}, {"message-id": "vz" + "9" * 32, "status": "Delivered"}]}
        result = self.client.post(self.url(), json=payload).json()
        self.assertEqual((result["received"], result["applied"], result["ignored"]), (3, 2, 1))
        self.assertEqual(self.challenges(a[0])[0].delivery_status, "delivered")
        self.assertEqual(self.challenges(b[0])[0].delivery_status, "failed")


if __name__ == "__main__":
    unittest.main()
