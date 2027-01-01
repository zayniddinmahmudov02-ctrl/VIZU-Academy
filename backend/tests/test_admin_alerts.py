"""Push message + bell row to the Super Admin for a new payment (services/vizu_pay/admin_alerts): who gets it, that a checkout
is never disturbed, and that every checkout calls it. The integration part needs VIZU_WB_TEST_DB_URL (DATABASE_NAME the same)."""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.core.config import settings
from app.models.user import User
from app.services.reminders import webpush
from app.services.vizu_pay import admin_alerts
from tests.medien_base import RECEIPT_PNG as PNG
from tests.medien_base import MedienBase

P256DH = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
AUTH = "BTBZMqHH6r4Tts7J_aSIgg"


class TestQueue(unittest.TestCase):
    buyer = User(username="ali", first_name="Ali", last_name="Valiyev")

    def test_no_thread_in_the_test_environment(self):
        with patch.object(settings, "APP_ENV", "test"), patch.object(admin_alerts._pool, "submit") as submit:
            admin_alerts.new_payment(self.buyer, "A1", 49000)
        submit.assert_not_called()

    def test_queued_with_name_product_and_amount(self):
        with patch.object(settings, "APP_ENV", "production"), patch.object(admin_alerts._pool, "submit") as submit:
            admin_alerts.new_payment(self.buyer, "A1, A2", 1_249_000)
        submit.assert_called_once_with(admin_alerts._run, "Ali Valiyev: A1, A2 — 1 249 000 so'm", "/admin/payments?tab=new-buyers", True)

    def test_a_failure_never_reaches_the_checkout(self):
        with patch.object(settings, "APP_ENV", "production"), patch.object(admin_alerts._pool, "submit", side_effect=RuntimeError("down")):
            with self.assertLogs(admin_alerts.log, "ERROR"):
                admin_alerts.new_payment(self.buyer, "A1", 49000)


class TestAdminAlerts(MedienBase):
    @classmethod
    def extra_setup(cls):
        public, private = webpush.generate_vapid_keys()
        cls.keys = patch.multiple(settings, VAPID_PUBLIC_KEY=public, VAPID_PRIVATE_KEY=private, REMINDERS_ENABLED=True)
        cls.keys.start()

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.audit_log import AuditLog
        from app.models.coin import CoinPurchaseOrder
        from app.models.notification import Notification
        from app.models.subscription_order import SubscriptionOrder

        cls.keys.stop()
        cls.sess.rollback()
        cls.sess.execute(delete(Notification).where(Notification.message.like(f"%{cls.tag}%")))  # also at other super admins of the test DB
        ids = [u.id for u in cls.users.values()]
        cls.sess.execute(delete(SubscriptionOrder).where(SubscriptionOrder.user_id.in_(ids)))
        cls.sess.execute(delete(CoinPurchaseOrder).where(CoinPurchaseOrder.user_id.in_(ids)))
        cls.sess.execute(delete(AuditLog).where(AuditLog.target_user_id.in_(ids)))
        cls.sess.commit()
        super().tearDownClass()

    def setUp(self):
        from sqlalchemy import delete

        from app.models.reminder import PushSubscription

        self.sess.rollback()
        self.sess.execute(delete(PushSubscription).where(PushSubscription.user_id.in_([u.id for u in self.users.values()])))
        self.sess.commit()
        self.sent, self.status = [], {}
        fake = patch("app.services.reminders.webpush.send", self._send)
        fake.start()
        self.addCleanup(fake.stop)

    def _send(self, endpoint, p256dh, auth, message, **kwargs):
        self.sent.append((endpoint, message, kwargs))
        return self.status.get(endpoint, 201)

    def device(self, who, name="pc"):
        from app.models.reminder import PushSubscription

        endpoint = f"https://fcm.googleapis.com/fcm/send/{self.tag}-{who}-{name}"
        self.sess.add(PushSubscription(user_id=self.users[who].id, endpoint=endpoint, p256dh=P256DH, auth=AUTH))
        self.sess.commit()
        return endpoint

    def bells(self, who, text):
        from sqlalchemy import func, select

        from app.models.notification import Notification

        return self.sess.scalar(select(func.count()).select_from(Notification)
                                .where(Notification.user_id == self.users[who].id, Notification.message == text))

    def mine(self):
        return [call for call in self.sent if self.tag in call[0]]

    def test_only_super_admins_get_it_and_gone_browsers_are_removed(self):
        from sqlalchemy import select

        from app.models.reminder import PushSubscription

        ok, gone = self.device("super", "phone"), self.device("super", "old")
        self.device("a")
        self.device("admin")
        self.status[gone] = 410
        body = f"{self.tag}: A1 — 49 000 so'm"
        admin_alerts.deliver(self.sess, body, admin_alerts.REQUESTS_LINK)

        self.assertEqual(sorted(call[0] for call in self.mine()), sorted([ok, gone]))
        _, message, options = self.mine()[0]
        self.assertEqual((message["title"], message["body"], message["url"]), (admin_alerts.TITLE, body, admin_alerts.REQUESTS_LINK))
        self.assertEqual((options["urgency"], options["ttl"], options["topic"]), ("high", 86400, None))
        self.assertEqual((self.bells("super", body), self.bells("admin", body), self.bells("a", body)), (1, 0, 0))
        left = self.sess.scalars(select(PushSubscription.endpoint).where(PushSubscription.user_id == self.users["super"].id)).all()
        self.assertEqual(left, [ok])

    def test_without_push_keys_the_bell_row_still_comes(self):
        self.device("super")
        body = f"{self.tag}: ohne Push"
        with patch.object(settings, "VAPID_PRIVATE_KEY", ""):
            self.assertEqual(admin_alerts.deliver(self.sess, body, admin_alerts.BOOKS_LINK), {"sent": 0, "failed": 0})
        self.assertEqual((self.mine(), self.bells("super", body)), ([], 1))

    def test_push_test_endpoint(self):
        url = "/admin/vizu-pay/push-test"
        self.api("post", url, None, expect=401)
        self.api("post", url, "a", expect=403)
        self.api("post", url, "admin", expect=403)
        self.api("post", url, "super", expect=409)
        own = self.device("super")
        self.device("a")
        self.assertEqual(self.api("post", url, "super").json(), {"sent": 1, "failed": 0})
        self.assertEqual([call[0] for call in self.sent], [own])

    def test_every_checkout_tells_the_admin(self):
        from app.core.storage.protected_local import ProtectedPaymentProofStorage
        from app.models.coin import CoinPurchaseOrder
        from app.services.auth import rate_limit
        from app.services.coin import purchases

        buyer, calls = self.users["a"], []
        paid = datetime.now(timezone(timedelta(hours=5))) - timedelta(hours=1)
        form = {"no_receipt": "true", "paid_date": paid.date().isoformat(), "paid_time": paid.strftime("%H:%M")}

        def expect(link=None):
            self.assertEqual(len(calls), 1, calls)
            args, _ = calls.pop()
            self.assertEqual(args[0].id, buyer.id)
            self.assertGreater(args[2], 0)
            self.assertEqual(args[3] if len(args) > 3 else admin_alerts.REQUESTS_LINK, link or admin_alerts.REQUESTS_LINK)

        with patch.object(admin_alerts, "new_payment", lambda *a, **kw: calls.append((a, kw))):
            for product in ("multilevel", "goethe-a1", "goethe-a2", "goethe-b1"):
                with self.subTest(product):
                    self.api("post", f"/vizu-pay/{product}/orders", "a", data=form)
                    expect()
            with patch.object(ProtectedPaymentProofStorage, "ROOT", self.disk_root()):
                self.api("post", "/vizu-pay/orders", "a", data={"plan": "A1", "payment_method": "UZCARD"}, files={"proof": ("r.png", PNG, "image/png")})
                expect()
            book = self.new_book("Alerts", pages=12, access_type="PAID", price=40000)
            with patch.object(rate_limit, "MAX_BOOK_PAYMENTS_PER_USER", 100), patch.object(rate_limit, "MAX_BOOK_PAYMENTS_PER_IP", 10_000):
                self.api("post", f"/medien/books/{book['id']}/payment-requests", "a", data={"no_receipt": "true", "transfer_date": form["paid_date"], "transfer_time": form["paid_time"]})
            expect(admin_alerts.BOOKS_LINK)
            order = CoinPurchaseOrder(user_id=buyer.id, package_name="Test pack", vc_amount=100, bonus_vc=0, price_uzs=10_000, currency="UZS", gateway="manual",
                                      status="PENDING")
            self.sess.add(order)
            self.sess.commit()
            purchases.submit_payment(self.sess, buyer, order.id, "Karta orqali o'tkazdim")
            expect(admin_alerts.COINS_LINK)
            purchases.submit_payment(self.sess, buyer, order.id, "Vaqtini tuzatdim: 12:40")
            self.assertEqual(calls, [])  # a corrected note is not a new payment

    def disk_root(self):
        from pathlib import Path

        return Path(self.tmp.name) / "proofs"


if __name__ == "__main__":
    unittest.main()
