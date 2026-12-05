"""Goethe A1 Modelltest product (services/vizu_pay/goethe_a1_product.py): 29 000 UZS (the server's price), Modelltest 1 free as a first attempt,
Modelltests 2-10 locked until the Super Admin approves the student's receipt, free for owners of the A1 course, a refund locks them again, a Goethe order
never blocks a course order, the Multilevel Premium is a separate product. Against PostgreSQL (VIZU_WB_TEST_DB_URL)."""

import asyncio
import io
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
LOCKED = list(range(2, 11))


class TestRoutes(unittest.TestCase):
    def test_anonymous_gets_401(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:
            self.skipTest("httpx not installed")
        from app.main import app

        c = TestClient(app)
        self.assertEqual(c.get("/api/v1/vizu-pay/goethe-a1").status_code, 401)
        self.assertEqual(c.post("/api/v1/vizu-pay/goethe-a1/orders").status_code, 401)

    def test_order_form_has_no_amount_field(self):
        import importlib
        import inspect

        student_router = importlib.import_module("app.api.vizu_pay.router")
        names = set(inspect.signature(student_router.goethe_a1_create_order).parameters)
        self.assertIn("proof", names)
        self.assertTrue(names.isdisjoint({"amount", "final_amount", "price", "base_amount", "promo_code"}), names)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL")
class TestGoetheA1Product(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine, func, select, text
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401
        from app.core.storage.protected_local import ProtectedPaymentProofStorage
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.user import User

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine, expire_on_commit=False)
        with cls.Session() as db:
            provider = db.scalar(select(CertificationProvider).where(CertificationProvider.code == "GOETHE"))
            level = db.scalar(select(MockExamLevel).where(MockExamLevel.provider_id == provider.id, MockExamLevel.level == "A1")) if provider else None
            if level is not None and db.scalar(select(func.count()).select_from(ModelTest).where(ModelTest.level_id == level.id)):
                raise unittest.SkipTest("the test database already holds Goethe A1 Modelltests")
            cls.created_provider = provider is None
            if provider is None:
                provider = CertificationProvider(name="Goethe", code="GOETHE", is_active=True)
                db.add(provider)
                db.flush()
            cls.created_level = level is None
            if level is None:
                level = MockExamLevel(provider_id=provider.id, level="A1", is_active=True, sort_order=1)
                db.add(level)
                db.flush()
            tests = [ModelTest(level_id=level.id, title=f"Modelltest {n}", status="PUBLISHED" if n < 4 else "DRAFT", sort_order=n) for n in range(1, 11)]
            db.add_all(tests)
            tag = uuid.uuid4().hex[:6]
            users = []
            for name, role in (("a", "STUDENT"), ("b", "STUDENT"), ("c", "STUDENT"), ("d", "STUDENT"), ("s", "SUPER_ADMIN")):
                u = User(email=f"ga1p-{name}-{tag}@test.local", username=f"ga1p_{name}_{tag}", password_hash="x", is_active=True, is_verified=True,
                         is_superuser=role == "SUPER_ADMIN", role=role, is_banned=False, preferred_language="uz", premium_until=None)
                db.add(u)
                users.append(u)
            db.commit()
            cls.provider_id, cls.level_id = provider.id, level.id
            cls.test_ids = [t.id for t in tests]
            cls.user_ids = [u.id for u in users]
            cls.setting_before = db.execute(text("SELECT value FROM app_settings WHERE key = 'goethe_a1_modelltest'")).scalar()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.storage = patch.object(ProtectedPaymentProofStorage, "ROOT", Path(cls.tmp.name))
        cls.storage.start()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete, text

        from app.models.audit_log import AuditLog
        from app.models.certification_provider import CertificationProvider
        from app.models.mock_exam_level import MockExamLevel
        from app.models.model_test import ModelTest
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(ModelTest).where(ModelTest.id.in_(cls.test_ids)))
            if cls.created_level:
                db.execute(delete(MockExamLevel).where(MockExamLevel.id == cls.level_id))
            if cls.created_provider:
                db.execute(delete(CertificationProvider).where(CertificationProvider.id == cls.provider_id))
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(cls.user_ids)))
            db.execute(delete(AuditLog).where(AuditLog.target_user_id.in_(cls.user_ids)))
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))  # orders and entitlements cascade
            if cls.setting_before is None:
                db.execute(text("DELETE FROM app_settings WHERE key = 'goethe_a1_modelltest'"))
            db.commit()
        cls.storage.stop()
        cls.tmp.cleanup()
        cls.engine.dispose()

    # ------------------------------------------------------------------ helpers
    def users(self, db):
        from app.models.user import User

        db.info.clear()  # access checks are cached per session
        return [db.get(User, i) for i in self.user_ids]

    def order(self, db, user, *, receipt=True, no_receipt=False, paid=None):
        from starlette.datastructures import Headers, UploadFile

        from app.services.vizu_pay import goethe_a1_product as ga1

        proof = UploadFile(file=io.BytesIO(PNG), filename="chek.png", headers=Headers({"content-type": "image/png"})) if receipt else None
        paid_date, paid_time = paid if paid else (None, None)
        return asyncio.run(ga1.create_order(db, user, no_receipt=no_receipt, paid_date=paid_date, paid_time=paid_time, note=None, proof=proof, ip=None))

    def open_numbers(self, db, user):
        """Modelltest numbers the student may open."""
        from app.models.model_test import ModelTest
        from app.services.vizu_pay.access import can_access_model_test

        db.info.clear()
        user = db.get(type(user), user.id)
        return [t.sort_order for t in (db.get(ModelTest, i) for i in self.test_ids) if can_access_model_test(t, user)]

    # ------------------------------------------------------------------ tests
    def test_1_price_first_test_free_payment_and_refund(self):
        from app.services.vizu_pay import goethe_a1_product as ga1
        from app.services.vizu_pay import multilevel_premium as ml
        from app.services.vizu_pay.access import has_multilevel_premium
        from app.services.vizu_pay.admin_service import AdminVizuPayService
        from app.services.vizu_pay.service import VizuPayError, VizuPayService

        with self.Session() as db:
            a, b, c, d, admin = self.users(db)
            st = ga1.status(db, a)
            self.assertEqual((st["product"]["price"], st["product"]["currency"], st["entitled"], st["included_with_a1"], st["has_access"]), (29_000, "UZS", False, False, False))
            self.assertEqual((st["tests"]["total"], st["tests"]["free"], st["tests"]["locked"]), (10, 1, 9))
            self.assertEqual(st["cards"][0]["number"], "9860040114063742")  # the existing payment card, nothing invented
            self.assertEqual(self.open_numbers(db, a), [1])  # Modelltest 1 is the free preview, 2-10 are locked

            for kwargs, detail in (({"receipt": False}, "RECEIPT_REQUIRED"), ({"receipt": False, "no_receipt": True}, "PAID_AT_REQUIRED"),
                                   ({"receipt": True, "no_receipt": True, "paid": ("2026-12-01", "10:00")}, "RECEIPT_AND_NO_RECEIPT")):
                with self.assertRaises(HTTPException, msg=kwargs) as ctx:
                    self.order(db, a, **kwargs)
                self.assertEqual(ctx.exception.detail, detail)

            out = self.order(db, a)
            self.assertEqual((out["status"], out["plan"], out["final_amount"], out["product_category"], out["has_proof"]),
                             ("PENDING", "GA1_MODELLTEST", 29_000, "GOETHE_A1", True))
            with self.assertRaises(HTTPException) as ctx:  # one open request at a time
                self.order(db, a)
            self.assertEqual(ctx.exception.detail, "PAYMENT_REQUEST_ALREADY_PENDING")
            self.assertEqual(self.open_numbers(db, a), [1])  # pending opens nothing
            self.assertEqual(ga1.status(db, a)["pending_order"]["id"], out["id"])
            self.assertIsNone(ga1.status(db, b)["pending_order"])  # never someone else's request
            self.assertFalse(VizuPayService(db)._has_open_order(a))  # a Goethe request does not block a course order

            admin_svc = AdminVizuPayService(db)
            self.assertIn(out["id"], [o["id"] for o in admin_svc.list_orders(kind="goethe", status="PENDING")["items"]])
            self.assertNotIn(out["id"], [o["id"] for o in admin_svc.list_orders(kind="multilevel", status="PENDING")["items"]])
            approved = admin_svc.approve_order(out["id"], admin, None)
            self.assertEqual((approved["status"], approved["access_end_date"]), ("APPROVED", None))  # unlimited
            with self.assertRaises(VizuPayError):  # approval never runs twice
                admin_svc.approve_order(out["id"], admin, None)
            a = self.users(db)[0]
            self.assertTrue(ga1.status(db, a)["entitled"])
            self.assertEqual(self.open_numbers(db, a), list(range(1, 11)))
            self.assertFalse(has_multilevel_premium(a))  # the Multilevel product is untouched
            self.assertFalse(ml.status(db, a)["entitled"])
            with self.assertRaises(HTTPException) as ctx:
                self.order(db, a)
            self.assertEqual(ctx.exception.detail, "ALREADY_ENTITLED")

            admin_svc.refund_order(out["id"], "test refund", admin, None)
            a = self.users(db)[0]
            self.assertFalse(ga1.status(db, a)["entitled"])
            self.assertEqual(self.open_numbers(db, a), [1])

    def test_2_rejection_keeps_it_locked_and_allows_a_new_request(self):
        from app.services.vizu_pay import goethe_a1_product as ga1
        from app.services.vizu_pay.admin_service import AdminVizuPayService

        with self.Session() as db:
            a, b, c, d, admin = self.users(db)
            out = self.order(db, b)
            AdminVizuPayService(db).reject_order(out["id"], "To'lov topilmadi", admin, None)
            st = ga1.status(db, self.users(db)[1])
            self.assertEqual((st["entitled"], st["last_rejected"]["reason"]), (False, "To'lov topilmadi"))
            self.assertEqual(self.open_numbers(db, b), [1])
            self.assertEqual(self.order(db, b)["status"], "PENDING")

    def test_3_a1_course_owner_gets_it_free_and_cannot_pay(self):
        from app.services.vizu_pay import goethe_a1_product as ga1
        from app.services.vizu_pay.admin_service import AdminVizuPayService

        with self.Session() as db:
            a, b, c, d, admin = self.users(db)
            self.assertEqual(self.open_numbers(db, c), [1])
            AdminVizuPayService(db).grant_access(None, c.email, "A1", 30, "Test", admin, None)
            st = ga1.status(db, self.users(db)[2])
            self.assertEqual((st["included_with_a1"], st["has_access"], st["entitled"]), (True, True, False))
            self.assertEqual(self.open_numbers(db, c), list(range(1, 11)))
            with self.assertRaises(HTTPException) as ctx:  # nothing to buy: the server refuses a second payment
                self.order(db, self.users(db)[2])
            self.assertEqual(ctx.exception.status_code, 409)
            self.assertTrue(ctx.exception.detail.startswith("INCLUDED_WITH_A1"))

    def test_4_price_and_sale_switch_are_the_servers(self):
        from app.models.user import User
        from app.services.vizu_pay import goethe_a1_product as ga1

        with self.Session() as db:
            a, b, c, d, admin = self.users(db)
            with self.assertRaises(HTTPException) as ctx:
                ga1.update_settings(db, admin, {"price": 10}, None)
            self.assertEqual(ctx.exception.status_code, 422)
            self.assertEqual(ga1.product(db)["price"], 29_000)
            ga1.update_settings(db, admin, {"price": 31_000}, None)
            self.assertEqual(self.order(db, d)["final_amount"], 31_000)  # the new price applies to new orders
            ga1.update_settings(db, admin, {"price": 29_000, "status": "DISABLED"}, None)
            self.assertFalse(ga1.product(db)["purchasable"])
            with self.assertRaises(HTTPException) as ctx:
                self.order(db, db.get(User, self.user_ids[3]))
            self.assertEqual(ctx.exception.detail, "PRODUCT_NOT_AVAILABLE")
            ga1.update_settings(db, admin, {"status": "ACTIVE"}, None)
            self.assertTrue(ga1.product(db)["purchasable"])

    def test_5_revenue_and_labels_know_the_plan(self):
        from app.services.vizu_pay import offers, plans, purchases

        self.assertEqual(offers.offer_label("GA1_MODELLTEST"), "Goethe A1 Modelltest")
        self.assertIn("GA1_MODELLTEST", plans.ALL_PLANS)
        self.assertIn("GA1_MODELLTEST", plans.REVENUE_PLANS)
        self.assertIn("GA1_MODELLTEST", offers.ENTITLEMENT_PLANS)
        self.assertIn("GA1_MODELLTEST", str(purchases.revenue_conditions()[1].compile(compile_kwargs={"literal_binds": True})))


if __name__ == "__main__":
    unittest.main()
