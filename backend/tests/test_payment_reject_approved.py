"""Admin → Payments: rejecting an already APPROVED payment (APPROVED → REJECTED, previous_status APPROVED).

Covers: pending rejection still works, reason validation, the entitlement of THIS order is revoked (learning data stays), notification, audit entry,
no second rejection, no block-counter side effect, the student can buy again, other students untouched, authorization (anonymous 401, every
non-super-admin role 403). The wallet reversal itself (idempotent ledger `order-vc-back:{id}`) is covered by test_checkout_vc / test_coin_*.
"""

import asyncio
import io
import os
import unittest
import uuid
from types import SimpleNamespace as NS

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
ZERO = "00000000-0000-0000-0000-000000000000"


class TestRejectRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing on the server
            raise unittest.SkipTest("httpx not installed")
        from app.main import app

        cls.app = app
        cls.client = TestClient(app)

    def tearDown(self):
        self.app.dependency_overrides.clear()

    def test_anonymous_gets_401(self):
        self.assertEqual(self.client.post(f"/api/v1/admin/vizu-pay/orders/{ZERO}/reject", json={"reason": "xxx"}).status_code, 401)

    def test_only_the_super_admin_may_reject(self):
        from app.api.dependencies.auth import get_current_user

        for role in ("STUDENT", "TEACHER", "SUPPORT", "CONTENT_MANAGER", "PAYMENT_MANAGER", "ADMIN"):
            self.app.dependency_overrides[get_current_user] = lambda role=role: NS(id=uuid.uuid4(), role=role)
            self.assertEqual(self.client.post(f"/api/v1/admin/vizu-pay/orders/{ZERO}/reject", json={"reason": "xxx"}).status_code, 403, role)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL")
class TestRejectApprovedAgainstDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.storage.protected_local import ProtectedPaymentProofStorage
        from app.models.user import User

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.storage = patch.object(ProtectedPaymentProofStorage, "ROOT", Path(cls.tmp.name))
        cls.storage.start()
        tag = uuid.uuid4().hex[:6]
        with cls.Session() as db:
            users = []
            for name, role in (("a", "STUDENT"), ("b", "STUDENT"), ("s", "SUPER_ADMIN")):
                u = User(email=f"rja-{name}-{tag}@test.local", username=f"rja_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                         is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz", premium_until=None)
                db.add(u)
                users.append(u)
            db.commit()
            cls.user_ids = [u.id for u in users]

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(cls.user_ids)))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_(cls.user_ids)))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))  # orders, entitlements, notifications cascade
            db.commit()
        cls.storage.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    # ------------------------------------------------------------------ helpers

    def users(self, db):
        from app.models.user import User

        db.info.clear()
        return [db.get(User, i) for i in self.user_ids]

    def order(self, db, user):
        from starlette.datastructures import Headers, UploadFile

        from app.services.vizu_pay import multilevel_premium as ml

        proof = UploadFile(file=io.BytesIO(PNG), filename="chek.png", headers=Headers({"content-type": "image/png"}))
        return asyncio.run(ml.create_order(db, user, promo_code=None, no_receipt=False, paid_date=None, paid_time=None, note=None, proof=proof, ip=None))

    def audit_rows(self, db, order_id, action):
        from sqlalchemy import select

        from app.models.audit_log import AuditLog

        return db.scalars(select(AuditLog).where(AuditLog.action == action, AuditLog.details.contains(str(order_id)))).all()

    # ------------------------------------------------------------------ tests

    def test_1_pending_rejection_unchanged_and_counts(self):
        from app.services.vizu_pay.admin_service import AdminVizuPayService
        from app.services.vizu_pay.service import VizuPayError

        with self.Session() as db:
            b, admin = self.users(db)[1], self.users(db)[2]
            svc = AdminVizuPayService(db)
            out = svc.reject_order(self.order(db, b)["id"], "Chek noaniq", admin, None)
            self.assertEqual((out["status"], out["previous_status"], out["rejection_reason"], out["rejection_count"]), ("REJECTED", "PENDING", "Chek noaniq", 1))
            with self.assertRaises(VizuPayError):  # a repeat is refused, nothing changes
                svc.reject_order(out["id"], "Chek noaniq", admin, None)
            from sqlalchemy import select

            from app.models.audit_log import AuditLog

            rows = db.scalars(select(AuditLog).where(AuditLog.action == "order_rejected", AuditLog.target_user_id == str(b.id))).all()
            self.assertEqual(len(rows), 1)

    def test_2_approved_rejection_full_flow(self):
        from sqlalchemy import select

        from app.models.notification import Notification
        from app.services.vizu_pay import multilevel_premium as ml
        from app.services.vizu_pay.admin_service import AdminVizuPayService
        from app.services.vizu_pay.service import VizuPayError, VizuPayService

        with self.Session() as db:
            a, b, admin = self.users(db)
            svc = AdminVizuPayService(db)
            oid = svc.approve_order(self.order(db, a)["id"], admin, None)["id"]
            self.assertTrue(ml.status(db, self.users(db)[0])["entitled"])

            for bad in ("", "  ", "ab"):  # a written reason (>= 3 characters) is required; nothing changes on a refusal
                with self.assertRaises(VizuPayError, msg=repr(bad)):
                    svc.reject_order(oid, bad, admin, None)
            self.assertTrue(ml.status(db, self.users(db)[0])["entitled"])
            self.assertEqual(self.audit_rows(db, oid, "order_approval_rejected"), [])

            out = svc.reject_order(oid, "Pul tushmagan", admin, None)
            self.assertEqual((out["status"], out["previous_status"], out["rejection_reason"], out["reviewed_by_email"]),
                             ("REJECTED", "APPROVED", "Pul tushmagan", admin.email))
            self.assertIsNotNone(out["reviewed_at"])
            self.assertEqual(out["review_flags"], [])
            self.assertEqual(out["rejection_count"], 0)  # a reversed approval is not the student's rejection
            self.assertFalse(ml.status(db, self.users(db)[0])["entitled"])  # access of this order ended
            self.assertTrue(any(h["user_id"] == str(a.id) and h["revoked_at"] is not None for h in ml.list_entitlements(db, include_revoked=True)))
            self.assertFalse(VizuPayService(db).is_user_blocked(a.id))

            rows = self.audit_rows(db, oid, "order_approval_rejected")
            self.assertEqual(len(rows), 1)
            self.assertEqual(str(rows[0].actor_id), str(admin.id))
            for part in ("APPROVED->REJECTED", "no bank refund", "Pul tushmagan"):
                self.assertIn(part, rows[0].details)
            notes = db.scalars(select(Notification).where(Notification.user_id == a.id, Notification.title.like("To'lov rad etildi%"))).all()
            self.assertEqual(len(notes), 1)

            with self.assertRaises(VizuPayError):  # repeated rejection / double click: refused, one audit row, one notification
                svc.reject_order(oid, "Pul tushmagan", admin, None)
            with self.assertRaises(VizuPayError):  # a rejected order cannot be approved or refunded afterwards
                svc.approve_order(oid, admin, None)
            with self.assertRaises(VizuPayError):
                svc.refund_order(oid, "x", admin, None)
            self.assertEqual(len(self.audit_rows(db, oid, "order_approval_rejected")), 1)

            # the student can buy again; another student's access is untouched
            self.assertEqual(self.order(db, self.users(db)[0])["status"], "PENDING")
            other = svc.approve_order(self.order(db, b)["id"], admin, None)
            self.assertEqual(other["status"], "APPROVED")
            self.assertTrue(ml.status(db, self.users(db)[1])["entitled"])

    def test_3_manual_grant_is_not_rejected_here(self):
        from app.models.subscription_order import SubscriptionOrder
        from app.services.vizu_pay import plans as plan_config
        from app.services.vizu_pay.admin_service import AdminVizuPayService
        from app.services.vizu_pay.service import VizuPayError

        with self.Session() as db:
            a, admin = self.users(db)[0], self.users(db)[2]
            order = SubscriptionOrder(id=uuid.uuid4(), user_id=a.id, plan="A1", duration_days=30, included_levels=["A1"], base_amount=0, discount_amount=0, final_amount=0,
                                      currency="UZS", payment_method="ADMIN", status=plan_config.STATUS_APPROVED, gateway=plan_config.GATEWAY_ADMIN_GRANT)
            db.add(order)
            db.commit()
            with self.assertRaises(VizuPayError):
                AdminVizuPayService(db).reject_order(str(order.id), "Noto'g'ri", admin, None)
            db.refresh(order)
            self.assertEqual(order.status, plan_config.STATUS_APPROVED)


if __name__ == "__main__":
    unittest.main()
