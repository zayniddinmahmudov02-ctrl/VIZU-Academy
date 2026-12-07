"""Ledger reconciliation: the ledger is the source of truth, everything cached must agree with it.

Checks (read-only, never "fixes" anything - a mismatch is a finding for the owner):
1. every user account: cached `balance` == sum(credits) - sum(debits) of its entries;
2. every transaction: sum(debits) == sum(credits) == `amount`;
3. the whole ledger: total debits == total credits;
4. reserved VC: RES_* balances == the VC held by open cash-out requests (per category);
5. purchase orders marked PAID must have their credit transaction.
Each run is stored in `coin_reconciliation_runs`."""

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.coin import (
    CoinLedgerAccount,
    CoinLedgerEntry,
    CoinLedgerTransaction,
    CoinPurchaseOrder,
    CoinReconciliationRun,
    CoinRedemptionItem,
    CoinRedemptionRequest,
)
from app.services.coin import config

OPEN = ("PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING", "FAILED")


def run(db: Session, actor_id=None) -> dict:
    mismatches: list[dict] = []
    signed = func.coalesce(func.sum(case((CoinLedgerEntry.direction == "C", CoinLedgerEntry.amount), else_=-CoinLedgerEntry.amount)), 0)
    rows = db.execute(
        select(CoinLedgerAccount.id, CoinLedgerAccount.code, CoinLedgerAccount.user_id, CoinLedgerAccount.balance, signed)
        .select_from(CoinLedgerAccount).outerjoin(CoinLedgerEntry, CoinLedgerEntry.account_id == CoinLedgerAccount.id)
        .where(CoinLedgerAccount.kind == "USER").group_by(CoinLedgerAccount.id)
    ).all()
    for account_id, code, user_id, cached, computed in rows:
        if int(cached) != int(computed):
            mismatches.append({"check": "account_balance", "account": str(account_id), "code": code, "user_id": str(user_id), "cached": int(cached), "from_entries": int(computed)})

    tx_rows = db.execute(
        select(CoinLedgerTransaction.id, CoinLedgerTransaction.reference, CoinLedgerTransaction.amount,
               func.coalesce(func.sum(case((CoinLedgerEntry.direction == "D", CoinLedgerEntry.amount), else_=0)), 0),
               func.coalesce(func.sum(case((CoinLedgerEntry.direction == "C", CoinLedgerEntry.amount), else_=0)), 0))
        .select_from(CoinLedgerTransaction).outerjoin(CoinLedgerEntry, CoinLedgerEntry.transaction_id == CoinLedgerTransaction.id).group_by(CoinLedgerTransaction.id)
    ).all()
    total_d = total_c = 0
    for tx_id, reference, amount, d, c in tx_rows:
        total_d += int(d)
        total_c += int(c)
        if not (int(d) == int(c) == int(amount)):
            mismatches.append({"check": "transaction_balance", "transaction": str(tx_id), "reference": reference, "amount": int(amount), "debits": int(d), "credits": int(c)})
    if total_d != total_c:
        mismatches.append({"check": "ledger_total", "debits": total_d, "credits": total_c})

    held = {c: 0 for c in config.CATEGORIES}
    for category, amount in db.execute(select(CoinRedemptionItem.category, func.coalesce(func.sum(CoinRedemptionItem.vc_amount), 0)).join(
            CoinRedemptionRequest, CoinRedemptionRequest.id == CoinRedemptionItem.request_id).where(CoinRedemptionRequest.status.in_(OPEN)).group_by(CoinRedemptionItem.category)):
        held[category] = int(amount)
    for category, code in config.RESERVED.items():
        reserved = int(db.scalar(select(func.coalesce(func.sum(CoinLedgerAccount.balance), 0)).where(CoinLedgerAccount.kind == "USER", CoinLedgerAccount.code == code)) or 0)
        if reserved != held[category]:
            mismatches.append({"check": "reserved_vs_requests", "category": category, "reserved_accounts": reserved, "open_requests": held[category]})

    for (order_id,) in db.execute(select(CoinPurchaseOrder.id).where(CoinPurchaseOrder.status == "PAID", CoinPurchaseOrder.credit_tx_id.is_(None))):
        mismatches.append({"check": "paid_order_without_credit", "order": str(order_id)})

    record = CoinReconciliationRun(status="OK" if not mismatches else "MISMATCH", accounts_checked=len(rows), transactions_checked=len(tx_rows), mismatches=mismatches[:200] or None,
                                   triggered_by=actor_id)
    db.add(record)
    db.commit()
    return {"id": str(record.id), "status": record.status, "accounts_checked": record.accounts_checked, "transactions_checked": record.transactions_checked,
            "mismatches": mismatches[:200], "mismatch_count": len(mismatches), "created_at": record.created_at}


def history(db: Session, limit: int = 20) -> list[dict]:
    return [{"id": str(r.id), "status": r.status, "accounts_checked": r.accounts_checked, "transactions_checked": r.transactions_checked,
             "mismatch_count": len(r.mismatches or []), "created_at": r.created_at}
            for r in db.scalars(select(CoinReconciliationRun).order_by(CoinReconciliationRun.created_at.desc()).limit(min(limit, 100)))]
