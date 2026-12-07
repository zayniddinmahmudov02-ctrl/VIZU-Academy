"""Economy dashboard numbers and CSV exports for administrators (read-only)."""

import csv
import io
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.coin import (
    CoinLedgerAccount,
    CoinLedgerEntry,
    CoinLedgerTransaction,
    CoinPurchaseOrder,
    CoinRedemptionRequest,
    CoinWallet,
)
from app.services.coin import rewards


def period(name: str, start: datetime | None = None, end: datetime | None = None, now: datetime | None = None) -> tuple[datetime | None, datetime | None]:
    now = now or datetime.now(timezone.utc)
    if name == "today":
        return rewards.period_start(now, "day"), None
    if name == "7d":
        return now - timedelta(days=7), None
    if name == "30d":
        return now - timedelta(days=30), None
    if name == "month":
        return rewards.period_start(now, "month"), None
    if name == "custom":
        return start, end
    return None, None


def _between(column, start, end):
    conds = []
    if start is not None:
        conds.append(column >= start)
    if end is not None:
        conds.append(column < end)
    return conds


def _net_credit(db: Session, code: str, user_scope: str | None = None) -> int:
    """Credits - debits on the system account `code` (ISSUE_* run negative: total issued = -net)."""
    signed = func.coalesce(func.sum(case((CoinLedgerEntry.direction == "C", CoinLedgerEntry.amount), else_=-CoinLedgerEntry.amount)), 0)
    return int(db.scalar(select(signed).join(CoinLedgerAccount, CoinLedgerAccount.id == CoinLedgerEntry.account_id).where(CoinLedgerAccount.user_id.is_(None), CoinLedgerAccount.code == code)) or 0)


def dashboard(db: Session, start: datetime | None = None, end: datetime | None = None) -> dict:
    issued = {c: -_net_credit(db, f"ISSUE_{c}") for c in ("EARNED", "PURCHASED", "PROMO")}
    outstanding = {c: int(db.scalar(select(func.coalesce(func.sum(CoinLedgerAccount.balance), 0)).where(CoinLedgerAccount.kind == "USER", CoinLedgerAccount.code == c)) or 0)
                   for c in ("EARNED", "PURCHASED", "PROMO", "RES_EARNED", "RES_PURCHASED", "RES_PROMO")}
    wallets = dict(db.execute(select(CoinWallet.status, func.count()).group_by(CoinWallet.status)).all())

    order_range = _between(CoinPurchaseOrder.created_at, start, end)
    orders = {s: (int(n), int(total)) for s, n, total in db.execute(
        select(CoinPurchaseOrder.status, func.count(), func.coalesce(func.sum(CoinPurchaseOrder.price_uzs), 0)).where(*order_range).group_by(CoinPurchaseOrder.status))}
    red_range = _between(CoinRedemptionRequest.created_at, start, end)
    reds = {s: (int(n), int(vc), str(uzs)) for s, n, vc, uzs in db.execute(
        select(CoinRedemptionRequest.status, func.count(), func.coalesce(func.sum(CoinRedemptionRequest.vc_gross), 0), func.coalesce(func.sum(CoinRedemptionRequest.uzs_net), 0))
        .where(*red_range).group_by(CoinRedemptionRequest.status))}
    tx_range = _between(CoinLedgerTransaction.created_at, start, end)
    tx_count, tx_volume = db.execute(select(func.count(), func.coalesce(func.sum(CoinLedgerTransaction.amount), 0)).where(*tx_range)).one()
    open_red = ("PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING")

    return {
        "issued": {**issued, "total": sum(issued.values())},
        "spent": _net_credit(db, "SHOP") + _net_credit(db, "COURSES"), "redeemed": _net_credit(db, "REDEEMED"), "fees": _net_credit(db, "FEES"),
        "outstanding": {"earned": outstanding["EARNED"], "purchased": outstanding["PURCHASED"], "promotional": outstanding["PROMO"],
                        "total": outstanding["EARNED"] + outstanding["PURCHASED"] + outstanding["PROMO"]},
        "reserved": outstanding["RES_EARNED"] + outstanding["RES_PURCHASED"] + outstanding["RES_PROMO"],
        "wallets": {"active": int(wallets.get("ACTIVE", 0)), "restricted": int(wallets.get("RESTRICTED", 0)), "frozen": int(wallets.get("FROZEN", 0)), "closed": int(wallets.get("CLOSED", 0)),
                    "total": int(sum(wallets.values()))},
        "purchases": {"revenue_uzs": orders.get("PAID", (0, 0))[1], "successful": orders.get("PAID", (0, 0))[0], "pending": orders.get("PENDING", (0, 0))[0] + orders.get("AWAITING_REVIEW", (0, 0))[0],
                      "failed": orders.get("FAILED", (0, 0))[0], "refunded": orders.get("REFUNDED", (0, 0))[0]},
        "cashout": {"pending_count": sum(reds.get(s, (0, 0, "0"))[0] for s in open_red), "pending_vc": sum(reds.get(s, (0, 0, "0"))[1] for s in open_red),
                    "completed_count": reds.get("PAID", (0, 0, "0"))[0], "completed_uzs": reds.get("PAID", (0, 0, "0"))[2], "failed_count": reds.get("FAILED", (0, 0, "0"))[0]},
        "transactions": {"count": int(tx_count), "volume_vc": int(tx_volume)},
    }


def transactions_csv(db: Session, start: datetime | None = None, end: datetime | None = None, limit: int = 20000) -> str:
    rows = db.scalars(select(CoinLedgerTransaction).where(*_between(CoinLedgerTransaction.created_at, start, end)).order_by(CoinLedgerTransaction.created_at).limit(limit)).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["reference", "created_at", "type", "user_id", "amount_vc", "category", "related_type", "related_id", "description_key"])
    for r in rows:
        w.writerow([r.reference, r.created_at.isoformat(), r.type, r.user_id or "", int(r.amount), r.source_category or "", r.related_type or "", r.related_id or "", r.description_key or ""])
    return out.getvalue()


def rewards_csv(db: Session, start: datetime | None = None, end: datetime | None = None, limit: int = 20000) -> str:
    """Reward history for the Reward Rules report: one line per paid reward (user ids only - no names, e-mails or other personal data)."""
    from app.models.coin import CoinRewardEvent, CoinRewardRule

    rows = db.execute(select(CoinRewardEvent, CoinRewardRule.code).join(CoinRewardRule, CoinRewardRule.id == CoinRewardEvent.rule_id).where(
        *_between(CoinRewardEvent.created_at, start, end)).order_by(CoinRewardEvent.created_at).limit(limit)).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["created_at", "event_type", "rule", "user_id", "amount_vc", "event_ref"])
    for ev, code in rows:
        w.writerow([ev.created_at.isoformat(), ev.event_type, code, ev.user_id, int(ev.amount), ev.event_ref])
    return out.getvalue()


def withdrawals_csv(db: Session, start: datetime | None = None, end: datetime | None = None, limit: int = 20000) -> str:
    rows = db.scalars(select(CoinRedemptionRequest).where(*_between(CoinRedemptionRequest.created_at, start, end)).order_by(CoinRedemptionRequest.created_at).limit(limit)).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["id", "created_at", "status", "user_id", "vc_gross", "vc_fee", "vc_net", "rate_uzs_per_vc", "uzs_net", "payout_method", "payout_reference"])
    for r in rows:  # payout account numbers are never exported
        w.writerow([r.id, r.created_at.isoformat(), r.status, r.user_id, int(r.vc_gross), int(r.vc_fee), int(r.vc_net), r.rate_uzs_per_vc, r.uzs_net, r.payout_method, r.payout_reference or ""])
    return out.getvalue()
