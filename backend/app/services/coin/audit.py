"""Audit trail of the economy: one immutable `coin_audit_logs` row per admin / system action, written in the SAME database transaction as the change itself
(the caller commits). Never put secrets, payout account numbers or tokens into `before` / `after`."""

from sqlalchemy.orm import Session

from app.models.coin import CoinAuditLog


def record(db: Session, *, actor_id, action: str, entity: str, entity_id=None, target_user_id=None, before=None, after=None, reason: str | None = None,
           ip: str | None = None) -> CoinAuditLog:
    row = CoinAuditLog(actor_id=actor_id, action=action[:60], entity=entity[:40], entity_id=str(entity_id)[:80] if entity_id is not None else None,
                       target_user_id=target_user_id, before=before, after=after, reason=reason[:500] if reason else None, ip_address=ip)
    db.add(row)
    db.flush()
    return row
