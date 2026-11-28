"""Course payments (2026-11-29): student cancel, payment messages, the level card's request state, manual access grants, level filter,
and provider webhooks (verified-signature architecture with a test gateway — no real provider exists) against PostgreSQL
(VIZU_WB_TEST_DB_URL = a migrated test DB)."""

import hashlib
import hmac
import json
import os
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
SECRET = b"test-only-webhook-secret"


def _test_gateway():
    from app.services.vizu_pay import gateways

    class SignedGateway(gateways.PaymentGateway):
        name = "testpay"

        def requires_manual_proof(self) -> bool:
            return False

        def verify(self, order) -> bool:
            return False

        def parse_webhook(self, headers, body):
            signature = {k.lower(): v for k, v in headers.items()}.get("x-signature", "")
            if not hmac.compare_digest(signature, hmac.new(SECRET, body, hashlib.sha256).hexdigest()):
                raise gateways.InvalidWebhook
            data = json.loads(body)
            return gateways.PaymentEvent(data["order_id"], data["tx"], data["status"], data["amount"], data["currency"])

    return SignedGateway()


class TestRoutes(unittest.TestCase):
    def test_401_403_and_unconfigured_provider(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from types import SimpleNamespace

        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        oid = uuid.uuid4()
        admin = [("post", "/api/v1/admin/vizu-pay/enrollments", {"login": "a@b.uz", "offer_code": "A1", "reason": "test"}),
                 ("post", f"/api/v1/admin/vizu-pay/enrollments/{oid}/revoke", {"reason": "test"}),
                 ("get", f"/api/v1/admin/vizu-pay/orders/{oid}/transactions", None)]
        student = [("post", f"/api/v1/vizu-pay/orders/{oid}/cancel", None)]
        for method, url, body in admin + student:
            kwargs = {"json": body} if body is not None else {}
            self.assertEqual(getattr(client, method)(url, **kwargs).status_code, 401, url)
        for role in ("STUDENT", "TEACHER", "ADMIN", "PAYMENT_MANAGER"):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role, must_change_password=False)
            try:
                for method, url, body in admin:
                    kwargs = {"json": body} if body is not None else {}
                    self.assertEqual(getattr(client, method)(url, **kwargs).status_code, 403, (role, url))
            finally:
                app.dependency_overrides.pop(get_current_user, None)
        # no provider is configured: the callback URL answers 404 whatever is sent (nothing can open access)
        res = client.post("/api/v1/vizu-pay/webhooks/click", content=b"{}")
        self.assertEqual((res.status_code, res.json()["message"]), (404, "PAYMENT_PROVIDER_NOT_CONFIGURED"))
        self.assertEqual(client.post("/api/v1/vizu-pay/webhooks/manual", content=b"{}").status_code, 404)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestPaymentEnrollment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.services.vizu_pay import offers

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        cls.patch = patch.object(offers, "_read_overrides", lambda: {"sales": {"A2": True}, "free_lessons": 1})
        cls.patch.start()
        offers.invalidate_cache()

    @classmethod
    def tearDownClass(cls):
        from app.services.vizu_pay import offers

        cls.patch.stop()
        offers.invalidate_cache()
        cls.engine.dispose()

    def setUp(self):
        from app.services.vizu_pay import offers

        offers.invalidate_cache()
        self.db = self.Session()
        self.user_ids: list = []
        self.gateway = _test_gateway()

    def tearDown(self):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.payment_transaction import PaymentTransaction
        from app.models.user import User

        self.db.rollback()
        self.db.execute(delete(PaymentTransaction).where(PaymentTransaction.provider == "testpay"))
        self.db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_(self.user_ids) | AuditLog.actor_id.in_(self.user_ids)))
        self.db.execute(delete(User).where(User.id.in_(self.user_ids)))  # cascades orders + notifications
        self.db.commit()
        self.db.close()

    # helpers
    def user(self, role="STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:8]
        u = User(email=f"pay-{tag}@test.local", username=f"pay_{tag}", password_hash="x", is_active=True, is_verified=True,
                 is_superuser=False, role=role, is_banned=False, preferred_language="uz")
        self.db.add(u)
        self.db.commit()
        self.user_ids.append(u.id)
        return u

    def order(self, user, plan="A2", gateway="manual", status="PENDING", amount=99000):
        from app.models.subscription_order import SubscriptionOrder

        o = SubscriptionOrder(user_id=user.id, plan=plan, duration_days=30, base_amount=amount, final_amount=amount, payment_method="UZCARD",
                              status=status, included_levels=["A2"], gateway=gateway)
        self.db.add(o)
        self.db.commit()
        return o

    def notes(self, user):
        from sqlalchemy import select

        from app.models.notification import Notification

        return [n.title for n in self.db.scalars(select(Notification).where(Notification.user_id == user.id))]

    def sale(self, user):
        from app.services.lms.progress import level_sale

        self.db.info.clear()
        return level_sale(self.db.get(type(user), user.id), "A2")

    def callback(self, order, status="PAID", tx=None, amount=None, currency="UZS", sign=True):
        from app.services.vizu_pay import gateways, webhooks

        body = json.dumps({"order_id": str(order.id), "tx": tx or f"tx-{order.id.hex[:12]}", "status": status,
                           "amount": order.final_amount if amount is None else amount, "currency": currency}).encode()
        headers = {"X-Signature": hmac.new(SECRET, body, hashlib.sha256).hexdigest() if sign else "forged"}
        with patch.dict(gateways.GATEWAYS, {"testpay": self.gateway}):
            return webhooks.process(self.db, "testpay", headers, body, "10.0.0.1")

    def test_student_cancels_only_their_own_pending_order(self):
        from app.services.vizu_pay import VizuPayService

        student, other = self.user(), self.user()
        o = self.order(student)
        self.assertEqual(self.sale(student)["payment"]["status"], "PENDING")
        with self.assertRaises(HTTPException) as c:
            VizuPayService(self.db).cancel_order(other, str(o.id), None)
        self.assertEqual(c.exception.status_code, 404)
        out = VizuPayService(self.db).cancel_order(student, str(o.id), None)
        self.assertEqual(out["status"], "CANCELLED")
        with self.assertRaises(HTTPException) as c:
            VizuPayService(self.db).cancel_order(student, str(o.id), None)
        self.assertEqual((c.exception.status_code, c.exception.detail), (409, "ORDER_NOT_CANCELLABLE"))
        sale = self.sale(student)
        self.assertEqual((sale["owned"], sale["payment"]["status"]), (False, "CANCELLED"))
        self.assertFalse(VizuPayService(self.db)._has_open_order(student))  # a new request is possible at once
        self.assertEqual(VizuPayService(self.db).get_rejection_count(student.id), 0)

    def test_approval_confirms_and_rejection_explains(self):
        from app.services.vizu_pay import AdminVizuPayService

        student, admin = self.user(), self.user("SUPER_ADMIN")
        rejected = self.order(student)
        AdminVizuPayService(self.db).reject_order(str(rejected.id), "Chek o'qilmadi", admin, None)
        self.assertEqual(self.sale(student)["payment"]["status"], "REJECTED")
        self.assertIn("To'lov amalga oshmadi / Zahlung nicht bestätigt", self.notes(student))
        paid = self.order(student)
        AdminVizuPayService(self.db).approve_order(str(paid.id), admin, None)
        sale = self.sale(student)
        self.assertEqual((sale["owned"], sale["payment"]), (True, None))
        self.assertIn("To'lov tasdiqlandi / Zahlung bestätigt", self.notes(student))
        AdminVizuPayService(self.db).refund_order(str(paid.id), "qaytarildi", admin, None)
        self.assertEqual((self.sale(student)["owned"], self.sale(student)["payment"]["status"]), (False, "REFUNDED"))

    def test_manual_grant_is_audited_not_revenue_and_revocable(self):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog
        from app.services.vizu_pay import AdminVizuPayService, purchases

        student, admin = self.user(), self.user("SUPER_ADMIN")
        service = AdminVizuPayService(self.db)
        revenue = purchases.approved_revenue(self.db)
        count = purchases.course_purchase_totals(self.db)
        order = service.grant_access(None, student.email.upper(), "A2", 10, "Sinov uchun", admin, None)
        self.assertEqual((order["status"], order["final_amount"], order["payment_method"]), ("APPROVED", 0, "ADMIN"))
        self.assertTrue(self.sale(student)["owned"])
        self.assertEqual((purchases.approved_revenue(self.db), purchases.course_purchase_totals(self.db)), (revenue, count))
        listed = service.list_orders(level="A2", access="active", search=student.email)
        self.assertEqual([i["id"] for i in listed["items"]], [order["id"]])
        self.assertEqual(service.list_orders(level="B1", search=student.email)["total"], 0)
        with self.assertRaises(Exception):
            service.refund_order(order["id"], "x", admin, None)
        revoked = service.revoke_grant(order["id"], "Xato berildi", admin, None)
        self.assertEqual(revoked["status"], "CANCELLED")
        self.assertFalse(self.sale(student)["owned"])
        with self.assertRaises(Exception):
            service.revoke_grant(order["id"], "yana", admin, None)
        actions = set(self.db.scalars(select(AuditLog.action).where(AuditLog.target_user_id == student.id)))
        self.assertTrue({"course_access_granted", "course_access_revoked"} <= actions)

    def test_signed_callback_opens_access_once(self):
        student = self.user()
        o = self.order(student, gateway="testpay")
        first = self.callback(o)
        self.assertEqual((first["result"], first["duplicate"]), ("APPLIED", False))
        again = self.callback(o)
        self.assertEqual((again["result"], again["duplicate"]), ("APPLIED", True))
        self.db.refresh(o)
        self.assertEqual((o.status, o.gateway_reference), ("APPROVED", f"tx-{o.id.hex[:12]}"))
        self.assertTrue(self.sale(student)["owned"])
        self.assertEqual(self.notes(student).count("To'lov tasdiqlandi / Zahlung bestätigt"), 1)
        refunded = self.callback(o, status="REFUNDED")
        self.assertEqual(refunded["result"], "APPLIED")
        self.assertFalse(self.sale(student)["owned"])

    def test_callbacks_that_must_not_open_access(self):
        from app.services.vizu_pay import webhooks

        student = self.user()
        o = self.order(student, gateway="testpay")
        with self.assertRaises(HTTPException) as c:
            self.callback(o, sign=False)
        self.assertEqual(c.exception.status_code, 401)
        self.assertEqual(self.callback(o, tx="t1", amount=1)["result"], "MISMATCH")
        self.assertEqual(self.callback(o, tx="t2", currency="USD")["result"], "MISMATCH")
        manual = self.order(self.user(), gateway="manual")
        self.assertEqual(self.callback(manual, tx="t3")["result"], "MISMATCH")  # a manual order is never paid by a provider
        self.assertEqual(self.callback(o, status="FAILED", tx="t4")["result"], "APPLIED")
        self.assertEqual(self.callback(o, tx="t5")["result"], "IGNORED")  # paid after the failure: recorded, not applied
        self.db.refresh(o)
        self.assertEqual(o.status, "FAILED")
        self.assertFalse(self.sale(student)["owned"])
        history = webhooks.transactions_for_order(self.db, str(o.id))
        self.assertEqual([h["result"] for h in history], ["MISMATCH", "MISMATCH", "APPLIED", "IGNORED"])


if __name__ == "__main__":
    unittest.main()
