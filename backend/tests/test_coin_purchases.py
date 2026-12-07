"""VIZU Coin purchases: server-side price snapshot, manual approval, idempotent crediting (purchased VC + promotional bonus), refunds, automated-gateway callbacks (mock provider:
signature, amount / currency checks, duplicates, failures) and the purchase API guards. No real payment is ever made."""

import json
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException

from tests.coin_support import CoinDbCase


class MockGateway:
    """A fake automated provider: the body is JSON, the signature header must say 'valid'."""

    name = "mockpay"

    def requires_manual_proof(self):
        return False

    def verify(self, order):
        return False

    def parse_webhook(self, headers, body):
        from app.services.vizu_pay import gateways

        if headers.get("x-sig") != "valid":
            raise gateways.InvalidWebhook
        data = json.loads(body)
        return gateways.PaymentEvent(order_id=data["order_id"], transaction_id=data["tx"], status=data["status"], amount=data["amount"], currency=data.get("currency", "UZS"))


class TestPurchases(CoinDbCase):
    def package(self, db, vc=1000, bonus=0, price=50_000, **kw):
        from app.models.coin import CoinPackage

        p = CoinPackage(code=f"t-{uuid.uuid4().hex[:10]}", name="Test pack", vc_amount=vc, bonus_vc=bonus, price_uzs=price, is_active=kw.pop("is_active", True), **kw)
        db.add(p)
        db.commit()
        self.package_ids.append(p.id)
        return p

    def balances(self, db, uid):
        from app.services.coin import ledger

        return ledger.balances(db, uid)

    def test_only_active_packages_in_their_window_are_offered(self):
        from app.services.coin import purchases

        now = datetime.now(timezone.utc)
        with self.Session() as db:
            live = self.package(db)
            off = self.package(db, is_active=False)
            future = self.package(db, starts_at=now + timedelta(days=1))
            ended = self.package(db, ends_at=now - timedelta(days=1))
            ids = {p["id"] for p in purchases.list_packages(db)}
            self.assertIn(str(live.id), ids)
            self.assertTrue({str(off.id), str(future.id), str(ended.id)}.isdisjoint(ids))

    def test_the_order_takes_price_and_amount_from_the_server_snapshot(self):
        from app.services.coin import purchases

        with self.Session() as db:
            u = self.user(db)
            p = self.package(db, vc=500, bonus=50, price=30_000)
            order = purchases.create_order(db, u, p.id)
            p.price_uzs = 99_999  # a later price change does not touch an existing order
            db.commit()
            self.assertEqual((int(order.vc_amount), int(order.bonus_vc), int(order.price_uzs), order.status), (500, 50, 30_000, "PENDING"))
            self.assertEqual(sum(self.balances(db, u.id).values()), 0)  # nothing is credited before a confirmed payment

    def test_manual_flow_approval_credits_purchased_vc_and_bonus_as_promotional(self):
        from app.services.coin import purchases

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            order = purchases.create_order(db, u, self.package(db, vc=800, bonus=100, price=40_000).id)
            order = purchases.submit_payment(db, u, order.id, "Karta orqali o'tkazdim 12:30")
            self.assertEqual(order.status, "AWAITING_REVIEW")
            order = purchases.approve_manual(db, admin, order.id)
            b = self.balances(db, u.id)
            self.assertEqual((order.status, b["PURCHASED"], b["PROMO"], b["EARNED"]), ("PAID", 800, 100, 0))
            purchases.approve_manual(db, admin, order.id)  # a second approval is a no-op
            self.assertEqual(self.balances(db, u.id)["PURCHASED"], 800)

    def test_a_student_cannot_approve_or_see_foreign_orders(self):
        from app.services.coin import purchases

        with self.Session() as db:
            a, b = self.user(db), self.user(db)
            order = purchases.create_order(db, a, self.package(db).id)
            for call in (lambda: purchases.own_order(db, b, order.id), lambda: purchases.submit_payment(db, b, order.id, "I paid it, honest"), lambda: purchases.cancel_order(db, b, order.id)):
                with self.assertRaises(HTTPException) as cm:
                    call()
                self.assertEqual((cm.exception.status_code, cm.exception.detail), (404, "ORDER_NOT_FOUND"))

    def test_rejection_and_cancellation_credit_nothing(self):
        from app.services.coin import purchases

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            p = self.package(db)
            o1 = purchases.submit_payment(db, u, purchases.create_order(db, u, p.id).id, "paid by transfer")
            self.assertEqual(purchases.reject_manual(db, admin, o1.id, "no such transfer").status, "FAILED")
            with self.assertRaises(HTTPException):
                purchases.approve_manual(db, admin, o1.id)  # a rejected order cannot be approved afterwards
            o2 = purchases.create_order(db, u, p.id)
            self.assertEqual(purchases.cancel_order(db, u, o2.id).status, "CANCELLED")
            self.assertEqual(sum(self.balances(db, u.id).values()), 0)

    def test_refund_reverses_both_credits_once_and_not_when_the_vc_is_spent(self):
        from app.services.coin import ledger as L
        from app.services.coin import purchases

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            order = purchases.approve_manual(db, admin, purchases.submit_payment(db, u, purchases.create_order(db, u, self.package(db, vc=300, bonus=30).id).id, "transfer done").id)
            refunded = purchases.refund_order(db, admin, order.id, "duplicate payment")
            self.assertEqual((refunded.status, sum(self.balances(db, u.id).values())), ("REFUNDED", 0))
            with self.assertRaises(HTTPException) as cm:
                purchases.refund_order(db, admin, order.id, "again please")
            self.assertEqual(cm.exception.detail, "ORDER_NOT_REFUNDABLE")
            # spent VC: the refund is refused and nothing changes
            v = self.user(db)
            paid = purchases.approve_manual(db, admin, purchases.submit_payment(db, v, purchases.create_order(db, v, self.package(db, vc=100).id).id, "transfer done").id)
            L.post(db, tx_type="SPEND", legs=[L.debit("PURCHASED", 60, v.id), L.credit("SHOP", 60)], idempotency_key=f"t:{uuid.uuid4()}", user_id=v.id)
            db.commit()
            with self.assertRaises(HTTPException) as cm:
                purchases.refund_order(db, admin, paid.id, "customer asked")
            self.assertEqual(cm.exception.detail, "INSUFFICIENT_BALANCE")
            db.rollback()
            self.assertEqual(self.balances(db, v.id)["PURCHASED"], 40)

    def test_per_user_limit_open_order_cap_and_disabled_purchases(self):
        from app.services.coin import purchases, settings

        with self.Session() as db:
            u = self.user(db)
            once = self.package(db, per_user_limit=1)
            purchases.create_order(db, u, once.id)
            with self.assertRaises(HTTPException) as cm:
                purchases.create_order(db, u, once.id)
            self.assertEqual(cm.exception.detail, "PACKAGE_LIMIT_REACHED")
            many = self.package(db)
            for _ in range(4):
                purchases.create_order(db, u, many.id)
            with self.assertRaises(HTTPException) as cm:
                purchases.create_order(db, u, many.id)
            self.assertEqual(cm.exception.detail, "TOO_MANY_OPEN_ORDERS")
            admin = self.user(db, "SUPER_ADMIN")
            settings.update(db, admin, {"purchases_enabled": False})
            with self.assertRaises(HTTPException) as cm:
                purchases.create_order(db, self.user(db), many.id)
            self.assertEqual(cm.exception.detail, "PURCHASES_DISABLED")

    def test_an_unknown_provider_is_not_configured(self):
        from app.services.coin import purchases

        with self.Session() as db:
            u = self.user(db)
            with self.assertRaises(HTTPException) as cm:
                purchases.create_order(db, u, self.package(db).id, "payme")
            self.assertEqual((cm.exception.status_code, cm.exception.detail), (404, "PAYMENT_PROVIDER_NOT_CONFIGURED"))
            with self.assertRaises(HTTPException) as cm:
                purchases.process_webhook(db, "payme", {}, b"{}", None)
            self.assertEqual(cm.exception.status_code, 404)

    # ---- automated provider (mock) -------------------------------------------------------------------------------------------------------------------------------------

    def _auto_order(self, db, u, vc=200, bonus=0, price=20_000):
        from app.services.coin import purchases

        with patch.dict("app.services.vizu_pay.gateways.GATEWAYS", {"mockpay": MockGateway()}):
            return purchases.create_order(db, u, self.package(db, vc=vc, bonus=bonus, price=price).id, "mockpay")

    def _hook(self, db, order, status="PAID", tx=None, amount=None, currency="UZS", sig="valid"):
        from app.services.coin import purchases

        body = json.dumps({"order_id": str(order.id), "tx": tx or f"tx-{uuid.uuid4().hex[:8]}", "status": status, "amount": amount if amount is not None else int(order.price_uzs), "currency": currency}).encode()
        with patch.dict("app.services.vizu_pay.gateways.GATEWAYS", {"mockpay": MockGateway()}):
            return purchases.process_webhook(db, "mockpay", {"x-sig": sig}, body, "127.0.0.1")

    def test_a_signed_callback_credits_once_and_duplicates_are_ignored(self):
        with self.Session() as db:
            u = self.user(db)
            order = self._auto_order(db, u, vc=200, bonus=20)
            same = f"tx-{uuid.uuid4().hex[:12]}"  # unique per run: coin_payment_events persists in the long-lived test DB
            first = self._hook(db, order, tx=same)
            again = self._hook(db, order, tx=same)
            other_id = self._hook(db, order, tx=f"tx-{uuid.uuid4().hex[:12]}")  # a second PAID message for an already paid order changes nothing
            b = self.balances(db, u.id)
            self.assertEqual((first["result"], again["duplicate"], other_id["result"]), ("APPLIED", True, "IGNORED"))
            self.assertEqual((b["PURCHASED"], b["PROMO"]), (200, 20))

    def test_a_forged_or_unsigned_callback_changes_nothing(self):
        with self.Session() as db:
            u = self.user(db)
            order = self._auto_order(db, u)
            with self.assertRaises(HTTPException) as cm:
                self._hook(db, order, sig="forged")
            self.assertEqual(cm.exception.status_code, 401)
            self.assertEqual(sum(self.balances(db, u.id).values()), 0)

    def test_wrong_amount_or_currency_is_recorded_as_a_mismatch_and_not_credited(self):
        with self.Session() as db:
            u = self.user(db)
            order = self._auto_order(db, u, price=20_000)
            self.assertEqual(self._hook(db, order, amount=1)["result"], "MISMATCH")
            self.assertEqual(self._hook(db, order, currency="USD")["result"], "MISMATCH")
            self.assertEqual(sum(self.balances(db, u.id).values()), 0)
            self.assertEqual(self._hook(db, order)["result"], "APPLIED")  # the right message still works

    def test_failed_and_unknown_order_callbacks(self):
        from types import SimpleNamespace

        with self.Session() as db:
            u = self.user(db)
            order = self._auto_order(db, u)
            self.assertEqual(self._hook(db, order, status="FAILED")["result"], "APPLIED")
            db.refresh(order)
            self.assertEqual(order.status, "FAILED")
            self.assertEqual(self._hook(db, order, status="PAID")["result"], "IGNORED")  # a failed order is not revived by a later PAID
            self.assertEqual(self._hook(db, SimpleNamespace(id=uuid.uuid4(), price_uzs=1))["result"], "UNKNOWN_ORDER")
            self.assertEqual(sum(self.balances(db, u.id).values()), 0)

    def test_a_provider_refund_reverses_the_credit(self):
        with self.Session() as db:
            u = self.user(db)
            order = self._auto_order(db, u, vc=120, bonus=12)
            self._hook(db, order)
            self.assertEqual(self._hook(db, order, status="REFUNDED")["result"], "APPLIED")
            self.assertEqual(sum(self.balances(db, u.id).values()), 0)

    def test_a_manual_order_cannot_be_confirmed_by_a_callback_and_an_automated_one_not_by_hand(self):
        from app.services.coin import purchases

        with self.Session() as db:
            u, admin = self.user(db), self.user(db, "SUPER_ADMIN")
            auto = self._auto_order(db, u)
            with self.assertRaises(HTTPException) as cm:
                purchases.approve_manual(db, admin, auto.id)
            self.assertEqual(cm.exception.detail, "ORDER_NOT_MANUAL")
            manual = purchases.create_order(db, u, self.package(db).id)
            self.assertEqual(self._hook(db, manual)["result"], "MISMATCH")  # wrong gateway for this order

    # ---- API guards ----------------------------------------------------------------------------------------------------------------------------------------------------------

    def test_purchase_routes_need_a_login_and_the_webhook_needs_a_provider(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.main import app

        client = TestClient(app)
        oid = uuid.uuid4()
        for prefix in ("", "/api/v1"):
            for path in ("/coin/packages", "/coin/purchase-orders", f"/coin/purchase-orders/{oid}", "/wallet", "/wallet/transactions"):
                self.assertEqual(client.get(prefix + path).status_code, 401, prefix + path)
            for path in ("/coin/purchase-orders", f"/coin/purchase-orders/{oid}/payment", f"/coin/purchase-orders/{oid}/cancel"):
                self.assertEqual(client.post(prefix + path, json={}).status_code, 401, prefix + path)
            self.assertEqual(client.post(prefix + "/coin/webhooks/payme", content=b"{}").status_code, 404)  # no provider registered: nothing to verify, nothing credited
            self.assertEqual(client.post(prefix + "/coin/payout-webhooks/payme", content=b"{}").status_code, 404)
        for path in ("/admin/economy/purchases", f"/admin/economy/purchases/{oid}/approve", "/admin/economy/packages"):
            self.assertIn(client.get("/api/v1" + path).status_code, (401, 405))

    def test_purchase_bodies_reject_unknown_fields_such_as_a_client_price(self):
        from pydantic import ValidationError

        from app.api.coin.student import OrderIn, PaymentIn

        with self.assertRaises(ValidationError):
            OrderIn(package_id=uuid.uuid4(), price_uzs=1)
        with self.assertRaises(ValidationError):
            OrderIn(package_id=uuid.uuid4(), vc_amount=999999)
        with self.assertRaises(ValidationError):
            PaymentIn(note="paid by card", status="PAID")


if __name__ == "__main__":
    import unittest

    unittest.main()
