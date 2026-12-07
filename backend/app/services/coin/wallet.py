"""Wallets: one row per student (created on first use - nobody receives a balance or a wallet automatically), the balance summary and the transaction history.

Balances come from the ledger accounts (cached running balance per account, reconciled against the entries); the wallet row only carries the status and the KYC state.
Users never change a balance directly: every VC movement is `ledger.post()`. User-to-user transfers do not exist anywhere in this module or in the API."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.coin import CoinLedgerAccount, CoinLedgerEntry, CoinLedgerTransaction, CoinRedemptionRequest, CoinWallet
from app.services.coin import audit, config, ledger, notify

# which wallet statuses allow an operation
ALLOWED = {
    "credit": {"ACTIVE", "RESTRICTED"},  # rewards, verified purchases
    "spend": {"ACTIVE"},
    "purchase_order": {"ACTIVE"},
    "redeem": {"ACTIVE"},
}
OPEN_REDEMPTION = ("PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING", "FAILED")


def get_or_create(db: Session, user_id) -> CoinWallet:
    wallet = db.scalar(select(CoinWallet).where(CoinWallet.user_id == user_id))
    if wallet is None:
        db.execute(pg_insert(CoinWallet).values(user_id=user_id).on_conflict_do_nothing(constraint="uq_coin_wallets_user"))
        wallet = db.scalar(select(CoinWallet).where(CoinWallet.user_id == user_id))
    return wallet


def require_status(db: Session, user_id, operation: str) -> CoinWallet:
    wallet = get_or_create(db, user_id)
    if wallet.status not in ALLOWED[operation]:
        raise HTTPException(403, f"WALLET_{wallet.status}")
    return wallet


def pending_cashout(db: Session, user_id) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(CoinRedemptionRequest.vc_gross), 0)).where(
        CoinRedemptionRequest.user_id == user_id, CoinRedemptionRequest.status.in_(OPEN_REDEMPTION))) or 0)


def summary(db: Session, user_id) -> dict:
    wallet = get_or_create(db, user_id)
    b = ledger.balances(db, user_id)
    available = b["EARNED"] + b["PURCHASED"] + b["PROMO"]
    reserved = b["RES_EARNED"] + b["RES_PURCHASED"] + b["RES_PROMO"]
    week = datetime.now(timezone.utc) - timedelta(days=7)
    last = db.scalar(select(CoinLedgerTransaction).where(CoinLedgerTransaction.user_id == user_id, CoinLedgerTransaction.type == "EARN_REWARD").order_by(
        CoinLedgerTransaction.created_at.desc()).limit(1))
    return {
        "rate_uzs": config.VC_TO_UZS, "total_uzs": config.uzs(available + reserved), "available_uzs": config.uzs(available),
        "rewards_7d": int(db.scalar(select(func.coalesce(func.sum(CoinLedgerTransaction.amount), 0)).where(
            CoinLedgerTransaction.user_id == user_id, CoinLedgerTransaction.type == "EARN_REWARD", CoinLedgerTransaction.created_at >= week)) or 0),
        "last_reward": {"amount": int(last.amount), "label": label(last), "at": last.created_at} if last is not None else None,
        "status": wallet.status, "status_reason": wallet.status_reason if wallet.status != "ACTIVE" else None, "kyc_status": wallet.kyc_status,
        "total": available + reserved, "available": available, "earned": b["EARNED"], "purchased": b["PURCHASED"], "promotional": b["PROMO"], "reserved": reserved,
        "reserved_by_category": {"EARNED": b["RES_EARNED"], "PURCHASED": b["RES_PURCHASED"], "PROMO": b["RES_PROMO"]},
        "pending_cashout": pending_cashout(db, user_id),
    }


def set_status(db: Session, actor, user_id, status: str, reason: str, ip: str | None = None) -> CoinWallet:
    if status not in ("ACTIVE", "RESTRICTED", "FROZEN", "CLOSED"):
        raise HTTPException(422, "WALLET_STATUS_INVALID")
    if not reason or len(reason.strip()) < 5:
        raise HTTPException(422, "REASON_REQUIRED")
    wallet = get_or_create(db, user_id)
    previous = wallet.status
    if previous == "CLOSED" and status != "CLOSED":
        raise HTTPException(409, "WALLET_CLOSED")
    if status == "CLOSED" and (summary(db, user_id)["total"] > 0 or pending_cashout(db, user_id) > 0):
        raise HTTPException(409, "WALLET_NOT_EMPTY")
    wallet.status, wallet.status_reason, wallet.status_changed_by, wallet.status_changed_at = status, reason.strip()[:500], actor.id, datetime.now(timezone.utc)
    audit.record(db, actor_id=actor.id, action="wallet_status", entity="wallet", entity_id=wallet.id, target_user_id=user_id, before={"status": previous},
                 after={"status": status}, reason=reason, ip=ip)
    notify.wallet_status(db, user_id, status, reason.strip())
    db.commit()
    return wallet


# ---- history ------------------------------------------------------------------------------------------------------------------------------------------------------------------

KINDS = {
    "reward": ("EARN_REWARD", "PROMOTIONAL_CREDIT"),
    "purchase": ("PURCHASE", "PURCHASE_BONUS"),
    "spend": ("SPEND",),
    "cashout": ("REDEMPTION_REQUEST", "REDEMPTION_RESERVE", "REDEMPTION_RELEASE", "REDEMPTION_PAID", "REDEMPTION_FEE"),
    "admin": ("ADMIN_CREDIT", "ADMIN_DEBIT", "REFUND", "REVERSAL", "EXPIRATION"),
}


def _effects(db: Session, user_id, tx_ids: list) -> dict:
    """tx id -> (effect on the spendable balance, effect on the reserved balance) for this user."""
    out = {tid: [0, 0] for tid in tx_ids}
    if not tx_ids:
        return out
    rows = db.execute(
        select(CoinLedgerEntry.transaction_id, CoinLedgerAccount.code, CoinLedgerEntry.direction, CoinLedgerEntry.amount)
        .join(CoinLedgerAccount, CoinLedgerAccount.id == CoinLedgerEntry.account_id)
        .where(CoinLedgerEntry.transaction_id.in_(tx_ids), CoinLedgerAccount.user_id == user_id)
    ).all()
    for tid, code, direction, amount in rows:
        signed = int(amount) if direction == ledger.CREDIT else -int(amount)
        out[tid][1 if code.startswith("RES_") else 0] += signed
    return out


def label(tx: CoinLedgerTransaction) -> str:
    return config.LABELS_UZ.get(tx.description_key or "", config.LABELS_UZ.get(tx.type.lower(), "VIZU Coin"))


def serialize(tx: CoinLedgerTransaction, effect: list, admin: bool = False) -> dict:
    item = {
        "id": str(tx.id), "reference": tx.reference, "type": tx.type, "status": tx.status, "amount": int(tx.amount), "effect": effect[0], "reserved_effect": effect[1],
        "effect_uzs": config.uzs(effect[0]),
        "category": tx.source_category, "description": label(tx), "created_at": tx.created_at, "related_type": tx.related_type,
    }
    if admin:
        item.update(user_id=str(tx.user_id) if tx.user_id else None, related_id=tx.related_id, note=tx.description, reversal_of=str(tx.reversal_of) if tx.reversal_of else None,
                    idempotency_key=tx.idempotency_key, meta=tx.meta)
    return item


def transactions(db: Session, user_id, page: int = 1, page_size: int = 20, kind: str | None = None, date_from: datetime | None = None, date_to: datetime | None = None) -> dict:
    page, page_size = max(1, page), min(max(1, page_size), 100)
    query = select(CoinLedgerTransaction).where(CoinLedgerTransaction.user_id == user_id)
    if date_from is not None:
        query = query.where(CoinLedgerTransaction.created_at >= date_from)
    if date_to is not None:
        query = query.where(CoinLedgerTransaction.created_at < date_to)
    if kind:
        if kind not in KINDS:
            raise HTTPException(422, "KIND_INVALID")
        query = query.where(CoinLedgerTransaction.type.in_(KINDS[kind]))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(CoinLedgerTransaction.created_at.desc(), CoinLedgerTransaction.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    effects = _effects(db, user_id, [r.id for r in rows])
    return {"items": [serialize(r, effects[r.id]) for r in rows], "page": page, "page_size": page_size, "total": int(total)}
