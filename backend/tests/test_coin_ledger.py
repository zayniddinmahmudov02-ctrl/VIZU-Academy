"""VIZU Coin ledger: double entry, idempotency, no negative balance, immutability (database triggers), reversals, concurrency, wallet summary, reconciliation.
Needs a migrated PostgreSQL (VIZU_WB_TEST_DB_URL). Ledger rows are immutable by design, so these tests leave rows behind: every test uses fresh random user ids."""

import os
import threading
import unittest
import uuid

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestLedgerPure(unittest.TestCase):
    def test_unbalanced_and_malformed_legs_are_refused_before_the_database(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        bad = {
            "LEDGER_UNBALANCED": [L.debit("ISSUE_EARNED", 10), L.credit("EARNED", 9, uid)],
            "LEDGER_NEEDS_TWO_LEGS": [L.credit("EARNED", 10, uid)],
            "LEDGER_AMOUNT_INVALID": [L.debit("ISSUE_EARNED", 0), L.credit("EARNED", 0, uid)],
            "LEDGER_ACCOUNT_INVALID": [L.debit("EARNED", 5), L.credit("EARNED", 5, uid)],  # a user account code without a user
        }
        for code, legs in bad.items():
            with self.subTest(code=code), self.assertRaises(HTTPException) as cm:
                L._validate(legs)
            self.assertEqual(cm.exception.detail, code)
        with self.assertRaises(HTTPException):
            L._validate([L.Leg("ISSUE_EARNED", "D", 1.5), L.credit("EARNED", 1, uid)])  # amounts are integers
        with self.assertRaises(HTTPException):
            L._validate([L.Leg("ISSUE_EARNED", "D", True), L.credit("EARNED", 1, uid)])
        L._validate([L.debit("ISSUE_EARNED", 10), L.credit("EARNED", 10, uid)])


@unittest.skipUnless(DB_URL, "needs a migrated test database (VIZU_WB_TEST_DB_URL)")
class TestLedgerDb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=10), expire_on_commit=False)

    def _credit(self, db, uid, amount=100, category="EARNED", key=None):
        from app.services.coin import ledger as L

        tx, applied = L.credit_user(db, user_id=uid, category=category, amount=amount, tx_type="EARN_REWARD", idempotency_key=key or f"t:{uuid.uuid4()}")
        db.commit()
        return tx, applied

    def test_a_credit_moves_balance_and_writes_two_balanced_entries(self):
        from sqlalchemy import func, select

        from app.models.coin import CoinLedgerEntry
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        with self.Session() as db:
            tx, applied = self._credit(db, uid, 70)
            self.assertTrue(applied)
            self.assertEqual(L.balances(db, uid)["EARNED"], 70)
            self.assertEqual(int(tx.amount), 70)
            rows = db.execute(select(CoinLedgerEntry.direction, func.sum(CoinLedgerEntry.amount)).where(CoinLedgerEntry.transaction_id == tx.id).group_by(CoinLedgerEntry.direction)).all()
            self.assertEqual(dict((d, int(a)) for d, a in rows), {"D": 70, "C": 70})

    def test_the_same_idempotency_key_never_pays_twice(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        key = f"idem:{uuid.uuid4()}"
        with self.Session() as db:
            first, a1 = self._credit(db, uid, 40, key=key)
            second, a2 = self._credit(db, uid, 40, key=key)
            self.assertEqual((a1, a2, first.id), (True, False, second.id))
            self.assertEqual(L.balances(db, uid)["EARNED"], 40)

    def test_a_balance_can_never_go_negative(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        with self.Session() as db:
            self._credit(db, uid, 30)
            with self.assertRaises(HTTPException) as cm:
                L.post(db, tx_type="SHOP_PURCHASE", legs=[L.debit("EARNED", 31, uid), L.credit("SHOP", 31)], idempotency_key=f"t:{uuid.uuid4()}", user_id=uid)
            self.assertEqual((cm.exception.status_code, cm.exception.detail), (409, "INSUFFICIENT_BALANCE"))
            db.rollback()
            self.assertEqual(L.balances(db, uid)["EARNED"], 30)

    def test_completed_rows_cannot_be_updated_or_deleted(self):
        from sqlalchemy import text
        from sqlalchemy.exc import DBAPIError

        uid = uuid.uuid4()
        with self.Session() as db:
            tx, _ = self._credit(db, uid, 5)
            for sql in ("UPDATE coin_ledger_transactions SET amount = 999 WHERE id = :i", "DELETE FROM coin_ledger_transactions WHERE id = :i",
                        "UPDATE coin_ledger_entries SET amount = 999 WHERE transaction_id = :i", "DELETE FROM coin_ledger_entries WHERE transaction_id = :i"):
                with self.subTest(sql=sql):
                    with self.assertRaises(DBAPIError):
                        db.execute(text(sql), {"i": tx.id})
                    db.rollback()

    def test_the_database_itself_refuses_an_unbalanced_transaction(self):
        from sqlalchemy import text
        from sqlalchemy.exc import DBAPIError

        from app.models.coin import CoinLedgerAccount, CoinLedgerEntry, CoinLedgerTransaction

        with self.Session() as db:
            acc = CoinLedgerAccount(kind="USER", code="EARNED", user_id=uuid.uuid4(), balance=0)
            db.add(acc)
            tx = CoinLedgerTransaction(reference="VCT-" + uuid.uuid4().hex[:16].upper(), type="EARN_REWARD", amount=10, currency="VC", idempotency_key=f"raw:{uuid.uuid4()}", status="COMPLETED")
            db.add(tx)
            db.flush()
            db.add(CoinLedgerEntry(transaction_id=tx.id, account_id=acc.id, direction="C", amount=10))  # no matching debit
            with self.assertRaises(DBAPIError):
                db.commit()
            db.rollback()
            self.assertIsNotNone(text)

    def test_reversal_mirrors_once_and_a_reversal_cannot_be_reversed(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        with self.Session() as db:
            tx, _ = self._credit(db, uid, 60)
            rev, applied = L.reverse(db, tx.id, reason="test")
            db.commit()
            self.assertTrue(applied)
            self.assertEqual((rev.type, rev.reversal_of), ("REVERSAL", tx.id))
            self.assertEqual(L.balances(db, uid)["EARNED"], 0)
            with self.assertRaises(HTTPException) as cm:
                L.reverse(db, tx.id, reason="again", idempotency_key=f"other:{uuid.uuid4()}")
            self.assertEqual(cm.exception.detail, "ALREADY_REVERSED")
            db.rollback()
            with self.assertRaises(HTTPException) as cm:
                L.reverse(db, rev.id, reason="undo")
            self.assertEqual(cm.exception.detail, "REVERSAL_CANNOT_BE_REVERSED")
            self.assertTrue(L.is_reversed(db, tx.id))

    def test_a_reversal_that_would_overdraw_is_refused(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        with self.Session() as db:
            tx, _ = self._credit(db, uid, 50)
            L.post(db, tx_type="SHOP_PURCHASE", legs=[L.debit("EARNED", 40, uid), L.credit("SHOP", 40)], idempotency_key=f"t:{uuid.uuid4()}", user_id=uid)
            db.commit()
            with self.assertRaises(HTTPException) as cm:
                L.reverse(db, tx.id, reason="clawback")
            self.assertEqual(cm.exception.detail, "INSUFFICIENT_BALANCE")
            db.rollback()

    def test_parallel_spends_cannot_overdraw(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        with self.Session() as db:
            self._credit(db, uid, 100)
        results = []

        def spend():
            with self.Session() as s:
                try:
                    L.post(s, tx_type="SHOP_PURCHASE", legs=[L.debit("EARNED", 60, uid), L.credit("SHOP", 60)], idempotency_key=f"par:{uuid.uuid4()}", user_id=uid)
                    s.commit()
                    results.append("ok")
                except HTTPException as exc:
                    s.rollback()
                    results.append(exc.detail)

        threads = [threading.Thread(target=spend) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(results), ["INSUFFICIENT_BALANCE"] * 5 + ["ok"])
        with self.Session() as db:
            self.assertEqual(L.balances(db, uid)["EARNED"], 40)

    def test_parallel_requests_with_one_key_apply_once(self):
        from app.services.coin import ledger as L

        uid = uuid.uuid4()
        key = f"race:{uuid.uuid4()}"
        applied = []

        def go():
            with self.Session() as s:
                try:
                    _, ok = L.credit_user(s, user_id=uid, category="EARNED", amount=25, tx_type="EARN_REWARD", idempotency_key=key)
                    s.commit()
                    applied.append(ok)
                except Exception as exc:  # noqa: BLE001
                    s.rollback()
                    applied.append(repr(exc))

        threads = [threading.Thread(target=go) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(applied.count(True), 1, applied)
        with self.Session() as db:
            self.assertEqual(L.balances(db, uid)["EARNED"], 25)

    def test_wallet_summary_separates_categories_and_has_no_hidden_credit(self):
        from app.services.coin import ledger as L
        from app.services.coin import wallet

        uid = uuid.uuid4()
        with self.Session() as db:
            self._credit(db, uid, 10, "EARNED")
            self._credit(db, uid, 20, "PURCHASED")
            self._credit(db, uid, 5, "PROMO")
            s = wallet.summary(db, uid)
            db.commit()
            self.assertEqual(s["total"], 35)
            self.assertEqual((s["earned"], s["purchased"], s["promotional"]), (10, 20, 5))
            self.assertEqual(sum(L.balances(db, uid).values()), 35)

    def test_new_wallets_start_empty_and_the_ledger_reconciles(self):
        from app.services.coin import reconcile, wallet

        uid = uuid.uuid4()
        with self.Session() as db:
            s = wallet.summary(db, uid)
            db.commit()
            self.assertEqual(s["total"], 0)
            result = reconcile.run(db)
            db.commit()
            self.assertEqual((result["status"], result["mismatch_count"]), ("OK", 0), result["mismatches"])


if __name__ == "__main__":
    unittest.main()
