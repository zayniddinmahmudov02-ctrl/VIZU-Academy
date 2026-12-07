"""Fraud monitoring of the economy: per-request throttles and risk flags for staff.

* Throttles are per process and per student (money endpoints are cheap to hit in a loop): `throttle()` raises 429 RATE_LIMITED.
* Risk flags (`coin_risk_flags`) are SIGNALS for administrators - a flag never freezes a wallet or blocks money by itself (an unverified signal must not punish a student); staff
  look at it, then dismiss it or restrict the wallet with a reason. One OPEN flag per (user, kind): the unique index makes repeated detections no-ops.
* Detectors: reward velocity (right after a reward and in `scan`), the same payout account used by several students, repeated failed purchases, many withdrawal requests."""

import time
from collections import deque
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.coin import CoinPayoutAccount, CoinPurchaseOrder, CoinRedemptionRequest, CoinRewardEvent, CoinRiskFlag
from app.services.coin import audit

REWARDS_PER_HOUR = 40
REWARDS_PER_DAY = 200
FAILED_PURCHASES_PER_DAY = 3
WITHDRAWALS_PER_DAY = 3

_hits: dict[tuple, deque] = {}


def throttle(user_id, action: str, limit: int, window_seconds: int) -> None:
    key = (str(user_id), action)
    now = time.monotonic()
    q = _hits.setdefault(key, deque())
    while q and now - q[0] > window_seconds:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "RATE_LIMITED")
    q.append(now)


def reset_throttles() -> None:
    _hits.clear()


def flag(db: Session, user_id, kind: str, severity: str = "MEDIUM", detail: dict | None = None) -> bool:
    """Opens a flag unless the same kind is already open for the user. True when a new one was written."""
    result = db.execute(pg_insert(CoinRiskFlag).values(user_id=user_id, kind=kind, severity=severity, detail=detail, status="OPEN").on_conflict_do_nothing())
    return bool(result.rowcount)


def after_reward(db: Session, user_id, now: datetime) -> None:
    hour = int(db.scalar(select(func.count()).select_from(CoinRewardEvent).where(CoinRewardEvent.user_id == user_id, CoinRewardEvent.created_at >= now - timedelta(hours=1))) or 0)
    if hour > REWARDS_PER_HOUR:
        flag(db, user_id, "REWARD_VELOCITY", "HIGH", {"rewards_last_hour": hour})


def scan(db: Session, now: datetime | None = None) -> dict:
    """Staff 'scan now': looks for patterns over the last 24 hours and the payout accounts; returns how many new flags were opened."""
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=1)
    opened = 0
    for uid, n in db.execute(select(CoinRewardEvent.user_id, func.count()).where(CoinRewardEvent.created_at >= since).group_by(CoinRewardEvent.user_id)
                             .having(func.count() > REWARDS_PER_DAY)):
        opened += flag(db, uid, "REWARD_VOLUME", "HIGH", {"rewards_last_24h": int(n)})
    for uid, n in db.execute(select(CoinPurchaseOrder.user_id, func.count()).where(CoinPurchaseOrder.status == "FAILED", CoinPurchaseOrder.created_at >= since)
                             .group_by(CoinPurchaseOrder.user_id).having(func.count() >= FAILED_PURCHASES_PER_DAY)):
        opened += flag(db, uid, "FAILED_PURCHASES", "MEDIUM", {"failed_last_24h": int(n)})
    for uid, n in db.execute(select(CoinRedemptionRequest.user_id, func.count()).where(CoinRedemptionRequest.created_at >= since).group_by(CoinRedemptionRequest.user_id)
                             .having(func.count() >= WITHDRAWALS_PER_DAY)):
        opened += flag(db, uid, "MANY_WITHDRAWALS", "MEDIUM", {"requests_last_24h": int(n)})
    shared = db.execute(select(CoinPayoutAccount.method, CoinPayoutAccount.account).group_by(CoinPayoutAccount.method, CoinPayoutAccount.account)
                        .having(func.count(func.distinct(CoinPayoutAccount.user_id)) > 1)).all()
    for method, account in shared:
        for (uid,) in db.execute(select(CoinPayoutAccount.user_id).where(CoinPayoutAccount.method == method, CoinPayoutAccount.account == account)):
            opened += flag(db, uid, "SHARED_PAYOUT_ACCOUNT", "HIGH", {"method": method})
    db.commit()
    return {"opened": opened}


def list_flags(db: Session, status: str | None = "OPEN", limit: int = 100) -> list[dict]:
    query = select(CoinRiskFlag).order_by(CoinRiskFlag.created_at.desc()).limit(min(limit, 500))
    if status:
        query = query.where(CoinRiskFlag.status == status)
    return [{"id": str(f.id), "user_id": str(f.user_id) if f.user_id else None, "kind": f.kind, "severity": f.severity, "detail": f.detail, "status": f.status,
             "created_at": f.created_at, "resolved_note": f.resolved_note} for f in db.scalars(query)]


def resolve(db: Session, actor, flag_id, status: str, note: str, ip: str | None = None) -> None:
    if status not in ("DISMISSED", "CONFIRMED") or not note or len(note.strip()) < 3:
        raise HTTPException(422, "FLAG_RESOLUTION_INVALID")
    row = db.get(CoinRiskFlag, flag_id)
    if row is None:
        raise HTTPException(404, "FLAG_NOT_FOUND")
    if row.status != "OPEN":
        raise HTTPException(409, "FLAG_ALREADY_RESOLVED")
    row.status, row.resolved_by, row.resolved_note = status, actor.id, note.strip()[:300]
    audit.record(db, actor_id=actor.id, action="risk_flag_resolved", entity="risk_flag", entity_id=row.id, target_user_id=row.user_id, before={"status": "OPEN"}, after={"status": status},
                 reason=note, ip=ip)
    db.commit()
