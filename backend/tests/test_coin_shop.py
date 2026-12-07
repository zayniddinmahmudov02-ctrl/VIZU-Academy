"""VIZU Coin Shop: atomic spending (promotional -> earned -> purchased), stock and limits, idempotent purchases, delivery failure rolls the debit back, refunds, equip rules,
shop API guards. Existing paid products (courses, tests) are not purchasable with VC."""

import threading
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException

from tests.coin_support import CoinDbCase


class TestShop(CoinDbCase):
    def product(self, db, price=100, **kw):
        from app.models.coin import CoinShopProduct

        p = CoinShopProduct(code=f"t-{uuid.uuid4().hex[:10]}", name="Test item", category=kw.pop("category", "AVATAR"), price_vc=price, is_active=kw.pop("is_active", True), **kw)
        db.add(p)
        db.commit()
        self.product_ids.append(p.id)
        return p

    def balances(self, db, uid):
        from app.services.coin import ledger

        return ledger.balances(db, uid)

    def buy(self, db, u, p, key=None, quantity=1):
        from app.services.coin import shop

        return shop.purchase(db, u, p.id, key or f"key-{uuid.uuid4().hex[:12]}", quantity)

    def test_a_purchase_debits_promo_first_then_earned_then_purchased(self):
        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 30, "PROMO")
            self.credit(db, u.id, 50, "EARNED")
            self.credit(db, u.id, 100, "PURCHASED")
            order = self.buy(db, u, self.product(db, price=120))
            b = self.balances(db, u.id)
            self.assertEqual((order.status, b["PROMO"], b["EARNED"], b["PURCHASED"]), ("COMPLETED", 0, 0, 60))

    def test_not_enough_vc_changes_nothing(self):
        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 50)
            p = self.product(db, price=100, stock=3)
            with self.assertRaises(HTTPException) as cm:
                self.buy(db, u, p)
            self.assertEqual((cm.exception.status_code, cm.exception.detail), (409, "INSUFFICIENT_BALANCE"))
            db.rollback()
            db.refresh(p)
            self.assertEqual((self.balances(db, u.id)["EARNED"], p.stock), (50, 3))

    def test_the_same_client_key_never_charges_twice(self):
        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 500)
            p = self.product(db, price=100)
            first = self.buy(db, u, p, "same-key-123")
            second = self.buy(db, u, p, "same-key-123")
            self.assertEqual(first.id, second.id)
            self.assertEqual(self.balances(db, u.id)["EARNED"], 400)

    def test_item_lands_in_the_inventory_and_can_be_equipped_one_per_category(self):
        from app.services.coin import shop

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 1000)
            a, b = self.product(db, 10, category="FRAME"), self.product(db, 10, category="FRAME")
            self.buy(db, u, a)
            self.buy(db, u, b)
            self.assertEqual({i["name"] for i in shop.inventory(db, u)}, {"Test item"})
            shop.set_equipped(db, u, a.id, True)
            shop.set_equipped(db, u, b.id, True)
            equipped = {i["product_id"] for i in shop.inventory(db, u) if i["equipped"]}
            self.assertEqual(equipped, {str(b.id)})
            other = self.user(db)
            with self.assertRaises(HTTPException) as cm:
                shop.set_equipped(db, other, a.id, True)  # not owned by this user
            self.assertEqual(cm.exception.detail, "ITEM_NOT_OWNED")

    def test_stock_limit_and_availability_rules(self):
        now = datetime.now(timezone.utc)
        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 10_000)
            scarce = self.product(db, 10, stock=1)
            self.buy(db, u, scarce)
            with self.assertRaises(HTTPException) as cm:
                self.buy(db, u, scarce)
            self.assertEqual(cm.exception.detail, "PRODUCT_NOT_AVAILABLE")  # sold out
            db.rollback()
            capped = self.product(db, 10, per_user_limit=2)
            self.buy(db, u, capped)
            self.buy(db, u, capped)
            with self.assertRaises(HTTPException) as cm:
                self.buy(db, u, capped)
            self.assertEqual(cm.exception.detail, "PURCHASE_LIMIT_REACHED")
            db.rollback()
            for p in (self.product(db, 10, is_active=False), self.product(db, 10, starts_at=now + timedelta(days=1)), self.product(db, 10, ends_at=now - timedelta(days=1))):
                with self.assertRaises(HTTPException) as cm:
                    self.buy(db, u, p)
                self.assertEqual(cm.exception.detail, "PRODUCT_NOT_AVAILABLE")
                db.rollback()

    def test_parallel_purchases_of_the_last_item_sell_it_once(self):
        from app.services.coin import fraud, shop

        with self.Session() as db:
            p = self.product(db, 10, stock=1)
            users = [self.user(db) for _ in range(5)]
            for u in users:
                self.credit(db, u.id, 100)
        results = []

        def go(u):
            with self.Session() as s:
                try:
                    shop.purchase(s, u, p.id, f"race-{uuid.uuid4().hex[:10]}", 1)
                    results.append("ok")
                except HTTPException as exc:
                    s.rollback()
                    results.append(exc.detail)

        fraud.reset_throttles()
        threads = [threading.Thread(target=go, args=(u,)) for u in users]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count("ok"), 1, results)
        with self.Session() as db:
            self.assertEqual(sum(1 for u in users if self.balances(db, u.id)["EARNED"] == 90), 1)

    def test_parallel_purchases_of_one_user_cannot_overspend(self):
        from app.services.coin import fraud, shop

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 100)
            p = self.product(db, 60)
        results = []

        def go():
            with self.Session() as s:
                try:
                    shop.purchase(s, u, p.id, f"race-{uuid.uuid4().hex[:10]}", 1)
                    results.append("ok")
                except HTTPException as exc:
                    s.rollback()
                    results.append(exc.detail)

        fraud.reset_throttles()
        threads = [threading.Thread(target=go) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count("ok"), 1, results)
        with self.Session() as db:
            self.assertEqual(self.balances(db, u.id)["EARNED"], 40)

    def test_a_failed_delivery_gives_the_vc_back_and_records_a_failed_order(self):
        from sqlalchemy import select

        from app.models.coin import CoinShopOrder
        from app.services.coin import shop

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 100)
            p = self.product(db, 40, stock=2)
            with patch.object(shop, "_deliver", side_effect=RuntimeError("storage down")):
                with self.assertRaises(HTTPException) as cm:
                    self.buy(db, u, p)
            self.assertEqual((cm.exception.status_code, cm.exception.detail), (502, "DELIVERY_FAILED"))
            db.refresh(p)
            self.assertEqual((self.balances(db, u.id)["EARNED"], p.stock), (100, 2))
            self.assertEqual(db.scalar(select(CoinShopOrder.status).where(CoinShopOrder.user_id == u.id)), "FAILED")

    def test_manual_delivery_waits_for_an_administrator_and_refund_restores_everything(self):
        from app.services.coin import shop

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            self.credit(db, u.id, 100)
            p = self.product(db, 70, stock=5, delivery_method="MANUAL")
            order = self.buy(db, u, p)
            self.assertEqual(order.status, "AWAITING_FULFILLMENT")
            self.assertEqual(shop.fulfill(db, admin, order.id).status, "COMPLETED")
            with self.assertRaises(HTTPException):
                shop.fulfill(db, admin, order.id)
            refunded = shop.refund_order(db, admin, order.id, "wrong item sent")
            db.refresh(p)
            self.assertEqual((refunded.status, self.balances(db, u.id)["EARNED"], p.stock), ("REFUNDED", 100, 5))
            with self.assertRaises(HTTPException) as cm:
                shop.refund_order(db, admin, order.id, "again please")
            self.assertEqual(cm.exception.detail, "ORDER_NOT_REFUNDABLE")

    def test_refund_of_an_inventory_item_removes_it_and_unequips(self):
        from app.services.coin import shop

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            self.credit(db, u.id, 50)
            p = self.product(db, 50, category="BADGE")
            order = self.buy(db, u, p)
            shop.set_equipped(db, u, p.id, True)
            shop.refund_order(db, admin, order.id, "by mistake")
            self.assertEqual(shop.inventory(db, u), [])

    def test_a_restricted_wallet_cannot_spend(self):
        from app.services.coin import wallet

        with self.Session() as db:
            u = self.user(db)
            self.credit(db, u.id, 100)
            wallet.get_or_create(db, u.id).status = "FROZEN"
            db.commit()
            with self.assertRaises(HTTPException) as cm:
                self.buy(db, u, self.product(db, 10))
            self.assertEqual(cm.exception.status_code, 403)
            db.rollback()
            self.assertEqual(self.balances(db, u.id)["EARNED"], 100)

    def test_bad_keys_quantities_and_the_disabled_shop(self):
        from app.services.coin import settings, shop

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            self.credit(db, u.id, 100)
            p = self.product(db, 10)
            for key, qty, code in (("short", 1, "IDEMPOTENCY_KEY_INVALID"), ("valid-key-1234", 0, "QUANTITY_INVALID"), ("valid-key-1234", 21, "QUANTITY_INVALID")):
                with self.assertRaises(HTTPException) as cm:
                    shop.purchase(db, u, p.id, key, qty)
                self.assertEqual(cm.exception.detail, code)
            settings.update(db, admin, {"shop_enabled": False})
            with self.assertRaises(HTTPException) as cm:
                shop.purchase(db, u, p.id, "valid-key-5678", 1)
            self.assertEqual(cm.exception.detail, "SHOP_DISABLED")

    def test_shop_has_no_course_or_exam_category(self):
        from app.models.coin import SHOP_CATEGORIES

        self.assertFalse({"COURSE", "EXAM", "MULTILEVEL", "GOETHE", "LESSON"} & set(SHOP_CATEGORIES))

    def test_shop_routes_need_a_login(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.main import app

        client = TestClient(app)
        pid = uuid.uuid4()
        for prefix in ("", "/api/v1"):
            for path in ("/coin-shop", f"/coin-shop/{pid}", "/coin-shop/my/orders", "/coin-shop/my/inventory"):
                self.assertEqual(client.get(prefix + path).status_code, 401, prefix + path)
            self.assertEqual(client.post(prefix + "/coin-shop/purchase", json={"product_id": str(pid), "idempotency_key": "abcdefgh1"}).status_code, 401)
            self.assertEqual(client.post(prefix + f"/coin-shop/my/inventory/{pid}/equip", json={"equipped": True}).status_code, 401)

    def test_purchase_body_rejects_a_client_supplied_price(self):
        from pydantic import ValidationError

        from app.api.coin.student import ShopBuyIn

        with self.assertRaises(ValidationError):
            ShopBuyIn(product_id=uuid.uuid4(), idempotency_key="abcdefgh1", price_vc=1)


if __name__ == "__main__":
    import unittest

    unittest.main()
