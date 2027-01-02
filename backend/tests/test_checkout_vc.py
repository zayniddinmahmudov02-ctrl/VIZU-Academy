"""VIZU Coin part payment at checkout (services/coin/checkout.py): the strict 50 % rule, atomic booking, give-back on every way an order ends, no full VC payment.
Database tests (VIZU_WB_TEST_DB_URL). Orders are made through the real Goethe A1 / Multilevel create_order (no receipt, date + time instead)."""

import asyncio
import unittest
import uuid
from datetime import datetime, timedelta, timezone

from tests.coin_support import CoinDbCase


def balance(db, user_id) -> int:
    from app.services.coin import ledger

    b = ledger.balances(db, user_id)
    return b["EARNED"] + b["PURCHASED"] + b["PROMO"]


def paid_at() -> tuple[str, str]:
    t = datetime.now(timezone.utc) - timedelta(days=1)
    return t.date().isoformat(), "10:00"


class TestCheckoutVc(CoinDbCase):
    def goethe(self, db, user, vc_amount=0):
        from app.services.vizu_pay import goethe_a1_product

        d, t = paid_at()
        return asyncio.run(goethe_a1_product.create_order(db, user, no_receipt=True, paid_date=d, paid_time=t, note=None, proof=None, ip=None, vc_amount=vc_amount))

    def rich(self, db, vc=1000):
        u = self.user(db)
        self.credit(db, u.id, vc)
        return u

    # ---- the rule
    def test_the_limit_is_half_the_price_rounded_down_in_whole_vc(self):
        from app.services.coin import checkout

        self.assertEqual(checkout.max_vc(29_000, 50), 145)
        self.assertEqual(checkout.max_vc(29_050, 50), 145)  # 14 525 so'm -> 145 VC, never rounded up
        self.assertEqual(checkout.max_vc(99, 50), 0)
        self.assertEqual(checkout.max_vc(0, 50), 0)
        self.assertEqual(checkout.max_vc(100_000, 50), 500)  # the owner's example: 100 000 so'm -> 500 VC = 50 000 so'm

    def test_the_admin_can_only_lower_the_ceiling_never_raise_it(self):
        from fastapi import HTTPException

        from app.services.coin import checkout, config, settings

        with self.Session() as db:
            admin = self.user(db, "SUPER_ADMIN")
            self.assertEqual(checkout.policy(db)["percent"], 50)
            settings.update(db, admin, {"checkout_vc_max_percent": 30})
            self.assertEqual(checkout.policy(db)["percent"], 30)
            self.assertEqual(checkout.max_vc(29_000, checkout.policy(db)["percent"]), 87)
            with self.assertRaises(HTTPException):
                settings.update(db, admin, {"checkout_vc_max_percent": 80})
            self.assertEqual(config.CHECKOUT_VC_MAX_PERCENT, 50)
            self.assertEqual(checkout.policy(db)["percent"], 30)

    def test_preview_shows_the_limit_the_choice_and_the_cash_part(self):
        from app.services.coin import checkout

        with self.Session() as db:
            u = self.rich(db, 1000)
            p = checkout.preview(db, u, 100_000, 300)
            self.assertEqual((p["max_vc"], p["selected_vc"], p["discount_uzs"], p["payable_uzs"], p["min_cash_uzs"]), (500, 300, 30_000, 70_000, 50_000))
            self.assertFalse(p["full_payment_allowed"])
            p = checkout.preview(db, u, 100_000, 900)  # more than half is shown as the maximum, with an error flag
            self.assertEqual((p["selected_vc"], p["payable_uzs"], p["error"]), (500, 50_000, "VC_LIMIT_EXCEEDED"))
            poor = self.user(db)
            self.credit(db, poor.id, 40)
            p = checkout.preview(db, poor, 100_000, 500)  # a small balance: use what there is, pay the rest in UZS
            self.assertEqual((p["max_vc"], p["selected_vc"], p["payable_uzs"]), (40, 40, 96_000))

    # ---- the order
    def test_a_goethe_order_can_use_half_of_the_price_in_vc(self):
        from app.models.subscription_order import SubscriptionOrder

        with self.Session() as db:
            u = self.rich(db, 1000)
            out = self.goethe(db, u, 145)
            self.assertEqual((out["vc_amount"], out["vc_discount_amount"], out["final_amount"], out["discount_amount"]), (145, 14_500, 14_500, 14_500))
            self.assertEqual(balance(db, u.id), 1000 - 145)
            order = db.get(SubscriptionOrder, uuid.UUID(out["id"]))
            self.assertEqual((order.vc_amount, order.final_amount, order.status), (145, 14_500, "PENDING"))

    def test_more_than_half_is_refused_and_books_nothing(self):
        from fastapi import HTTPException

        with self.Session() as db:
            u = self.rich(db, 1000)
            with self.assertRaises(HTTPException) as ctx:
                self.goethe(db, u, 146)
            self.assertEqual(ctx.exception.status_code, 422)
            self.assertIn("VC_LIMIT_EXCEEDED", str(ctx.exception.detail))
            with self.assertRaises(HTTPException):
                self.goethe(db, u, 29_000 // 100)  # 290 VC = the full price
            db.rollback()
            self.assertEqual(balance(db, u.id), 1000)

    def test_bad_amounts_a_low_balance_and_the_off_switch(self):
        from fastapi import HTTPException

        from app.services.coin import settings

        with self.Session() as db:
            u = self.rich(db, 50)
            for bad, status in ((-5, 422), ("abc", 422), (100, 409)):  # negative / not a number / more than the balance
                with self.assertRaises(HTTPException) as ctx:
                    self.goethe(db, u, bad)
                self.assertEqual(ctx.exception.status_code, status, bad)
                db.rollback()
            self.assertEqual(balance(db, u.id), 50)
            settings.update(db, self.user(db, "SUPER_ADMIN"), {"checkout_vc_enabled": False})
            with self.assertRaises(HTTPException) as ctx:
                self.goethe(db, u, 10)
            self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (403, "CHECKOUT_VC_DISABLED"))

    def test_no_vc_means_the_unchanged_order(self):
        with self.Session() as db:
            u = self.rich(db, 100)
            out = self.goethe(db, u, 0)
            self.assertEqual((out["vc_amount"], out["final_amount"], out["discount_amount"]), (0, 29_000, 0))
            self.assertEqual(balance(db, u.id), 100)

    def test_the_vc_origins_follow_the_shop_setting_promotional_first(self):
        from app.services.coin import ledger

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 100, "EARNED")
            self.credit(db, u.id, 100, "PROMO")
            self.goethe(db, u, 120)
            b = ledger.balances(db, u.id)
            self.assertEqual((b["PROMO"], b["EARNED"]), (0, 80))

    # ---- the VC come back
    def _order(self, db, u, vc=100):
        from app.models.subscription_order import SubscriptionOrder

        out = self.goethe(db, u, vc)
        return db.get(SubscriptionOrder, uuid.UUID(out["id"]))

    def test_cancel_reject_and_refund_give_the_vc_back_exactly_once(self):
        from app.services.vizu_pay import lifecycle

        with self.Session() as db:
            u = self.rich(db, 1000)
            admin = self.user(db, "SUPER_ADMIN")
            cancelled = self._order(db, u, 100)
            self.assertEqual(balance(db, u.id), 900)
            lifecycle.close(db, cancelled, "CANCELLED", "student", None)
            db.commit()
            self.assertEqual(balance(db, u.id), 1000)
            lifecycle.close(db, cancelled, "CANCELLED", "student", None)  # again: nothing more
            db.commit()
            self.assertEqual(balance(db, u.id), 1000)
            rejected = self._order(db, u, 60)
            lifecycle.close(db, rejected, "REJECTED", "bad receipt", admin)
            db.commit()
            self.assertEqual(balance(db, u.id), 1000)
            paid = self._order(db, u, 145)
            lifecycle.activate(db, paid, admin)
            db.commit()
            self.assertEqual(balance(db, u.id), 855)  # approved: the VC stay spent
            lifecycle.refund(db, paid, admin, "refund")
            db.commit()
            lifecycle.refund(db, paid, admin, "refund")
            db.commit()
            self.assertEqual(balance(db, u.id), 1000)

    def test_an_expired_order_returns_its_vc(self):
        from app.models.subscription_order import SubscriptionOrder
        from app.services.vizu_pay.service import VizuPayService

        with self.Session() as db:
            u = self.rich(db, 500)
            order = self._order(db, u, 100)
            order.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
            db.commit()
            VizuPayService(db)._sweep_expired(u.id)
            db.expire_all()
            self.assertEqual(db.get(SubscriptionOrder, order.id).status, "EXPIRED")
            self.assertEqual(balance(db, u.id), 500)

    def test_give_back_is_idempotent_and_ignores_orders_without_vc(self):
        from app.services.coin import checkout

        with self.Session() as db:
            u = self.rich(db, 500)
            order = self._order(db, u, 100)
            self.assertEqual(checkout.give_back(db, order, "x"), 100)
            self.assertEqual(checkout.give_back(db, order, "x"), 0)
            plain = self._order(db, self.rich(db, 10), 0)  # one open Goethe request per student, so another student
            self.assertEqual(checkout.give_back(db, plain, "x"), 0)
            db.commit()
            self.assertEqual(balance(db, u.id), 500)

    # ---- no full VC payment
    def test_a_course_can_no_longer_be_paid_completely_with_vc(self):
        from fastapi import HTTPException

        from app.services.coin import course_vc

        with self.Session() as db:
            u = self.rich(db, 1000)
            with self.assertRaises(HTTPException) as ctx:
                course_vc.purchase(db, u, "A1", f"key-{uuid.uuid4().hex[:12]}", True)
            self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (403, "FULL_VC_PAYMENT_NOT_ALLOWED"))
            offers = course_vc.list_offers(db, u)
            self.assertEqual((offers["enabled"], offers["items"]), (False, []))
            self.assertEqual(balance(db, u.id), 1000)

    def test_the_switch_hides_frames_and_backgrounds_from_the_shop(self):
        from unittest import mock

        from fastapi import HTTPException
        from sqlalchemy import select

        from app.models.coin import CoinShopProduct
        from app.services.coin import config, shop

        with self.Session() as db:
            u = self.rich(db, 1000)
            row = db.scalar(select(CoinShopProduct).where(CoinShopProduct.code == "fon_burgundy"))
            with mock.patch.object(config, "PROFILE_COSMETICS_IN_SHOP", False):
                self.assertFalse({p["category"] for p in shop.list_products(db, u)} & {"BACKGROUND", "FRAME", "MENU_BACKGROUND"})
                with self.assertRaises(HTTPException) as ctx:
                    shop.get_product(db, row.id, u)
                self.assertEqual(ctx.exception.status_code, 404)
                with self.assertRaises(HTTPException) as ctx:
                    shop.purchase(db, u, row.id, f"k-{uuid.uuid4().hex[:12]}")
                self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (404, "PRODUCT_NOT_AVAILABLE"))
            self.assertEqual(balance(db, u.id), 1000)
            self.assertTrue(row.is_active)  # nothing was deleted: the rows stay

    # ---- catalogue, Olingan / Aktiv
    def test_the_catalogue_lists_only_existing_products_with_the_half_price_vc_limit(self):
        from app.services.coin import catalog

        with self.Session() as db:
            u = self.rich(db, 1000)
            cat = catalog.catalog(db, u)
            keys = {i["key"] for i in cat["items"]}
            self.assertTrue({"product:multilevel", "product:goethe_a1"} <= keys)
            self.assertTrue(any(k.startswith("offer:") for k in keys))
            self.assertEqual(set(cat["categories"]) - {"VIDEO_COURSES", "GOETHE", "MULTILEVEL"}, set())  # no profile frames / backgrounds, only categories that hold a product
            self.assertFalse(cat["full_vc_payment"])
            ga = next(i for i in cat["items"] if i["key"] == "product:goethe_a1")
            self.assertEqual((ga["price_uzs"], ga["price_vc"], ga["max_vc"], ga["status"]), (29_000, 290, 145, "AVAILABLE"))
            for i in cat["items"]:
                if i["price_uzs"]:
                    self.assertLessEqual(i["max_vc_uzs"] * 2, i["price_uzs"], i["key"])  # never more than half of any price

    def test_olingan_and_aktiv_follow_the_order_and_the_entitlement(self):
        from app.services.coin import catalog
        from app.services.vizu_pay import lifecycle

        with self.Session() as db:
            u = self.rich(db, 1000)
            other = self.rich(db, 10)
            admin = self.user(db, "SUPER_ADMIN")
            order = self._order(db, u, 145)
            self.assertEqual(next(i for i in catalog.catalog(db, u)["items"] if i["key"] == "product:goethe_a1")["status"], "PENDING")
            self.assertEqual(catalog.my_products(db, u), {"owned": [], "active": []})  # a pending request is neither bought nor active
            lifecycle.activate(db, order, admin)
            db.commit()
            mine = catalog.my_products(db, u)
            self.assertEqual(len(mine["owned"]), 1)
            row = mine["owned"][0]
            self.assertEqual((row["method"], row["vc_spent"], row["uzs_paid"], row["original_price_uzs"], row["discount_uzs"], row["status"]), ("VC_PART", 145, 14_500, 29_000, 14_500, "ACTIVE"))
            self.assertEqual([a["key"] for a in mine["active"]], ["product:goethe_a1"])
            self.assertEqual(next(i for i in catalog.catalog(db, u)["items"] if i["key"] == "product:goethe_a1")["status"], "OWNED")
            self.assertEqual(catalog.my_products(db, other), {"owned": [], "active": []})  # only the caller's own
            lifecycle.refund(db, order, admin, "refund")
            db.commit()
            self.assertEqual(catalog.my_products(db, u), {"owned": [], "active": []})  # a refund ends the access

    # ---- over HTTP
    def test_the_quote_routes_need_a_login_and_the_order_form_carries_only_the_wanted_vc(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        app.dependency_overrides.pop(get_current_user, None)
        for path in ("/vizu-pay/quote?plan=A1", "/vizu-pay/multilevel/quote", "/vizu-pay/goethe-a1/quote", "/coin-shop/catalog", "/coin-shop/my/products"):
            self.assertEqual(client.get("/api/v1" + path).status_code, 401, path)
        with self.Session() as db:
            u = self.rich(db, 1000)
        app.dependency_overrides[get_current_user] = lambda: u
        self.addCleanup(app.dependency_overrides.pop, get_current_user, None)
        q = client.get("/api/v1/vizu-pay/goethe-a1/quote?vc_amount=500").json()
        self.assertEqual((q["vc"]["max_vc"], q["vc"]["selected_vc"], q["payable_amount"], q["vc"]["error"]), (145, 145, 14_500, "VC_LIMIT_EXCEEDED"))
        q = client.get("/api/v1/vizu-pay/multilevel/quote?vc_amount=100").json()
        self.assertEqual((q["vc"]["selected_vc"], q["payable_amount"]), (100, q["final_amount"] - 10_000))
        d, t = paid_at()
        over = client.post("/api/v1/vizu-pay/goethe-a1/orders", data={"no_receipt": "true", "paid_date": d, "paid_time": t, "vc_amount": "290"})
        self.assertEqual(over.status_code, 422)
        ok = client.post("/api/v1/vizu-pay/goethe-a1/orders", data={"no_receipt": "true", "paid_date": d, "paid_time": t, "vc_amount": "145"})
        self.assertEqual((ok.status_code, ok.json()["final_amount"], ok.json()["vc_amount"]), (200, 14_500, 145))


if __name__ == "__main__":
    unittest.main()
