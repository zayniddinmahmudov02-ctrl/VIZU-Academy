"""Reward engine: a verified learning / game event becomes EARNED VC according to the admin-configured rules (`coin_reward_rules`).

* The caller is trusted backend code that has already verified the event on the server (lesson completion, graded test, finished crossword room, finished Battle match,
  awarded medal ...). Nothing the browser sends reaches this module as a score or an amount.
* `event_ref` identifies the real event (e.g. "lesson:<id>", "attempt:<id>", "battle:<match id>"). One reward per (user, event type, event_ref) EVER: a second call for the same event
  returns None, so retries, double submits and re-evaluations never pay twice (unique key on (user, rule, event_ref) + the idempotency key of the ledger transaction).
* Among the rules that match an event (type, level, minimum score, activity filter, date window, limits) the first by priority then amount is paid - one reward per event, not a sum.
* Limits per rule and student: daily / weekly / monthly number of rewards (Tashkent calendar days, UTC+5), `max_total` VC, and `repeatable` (False = once per student ever).
* Grants run in the CALLER'S transaction (flush only) under a per-student advisory lock, so two parallel events cannot both slip under a limit."""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.coin import CoinRewardEvent, CoinRewardRule
from app.services.coin import config, fraud, ledger, notify, settings, wallet

logger = logging.getLogger(__name__)
TASHKENT = timezone(timedelta(hours=5))


def period_start(now: datetime, period: str) -> datetime:
    local = now.astimezone(TASHKENT).replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "week":
        local -= timedelta(days=local.weekday())
    elif period == "month":
        local = local.replace(day=1)
    return local.astimezone(timezone.utc)


def _activity_matches(required: dict | None, context: dict | None) -> bool:
    if not required:
        return True
    context = context or {}
    for key, wanted in required.items():
        wanted_values = wanted if isinstance(wanted, list) else [wanted]
        if context.get(key) not in wanted_values:
            return False
    return True


def matching_rules(db: Session, event_type: str, *, score: int | None = None, level: str | None = None, context: dict | None = None,
                   now: datetime | None = None) -> list[CoinRewardRule]:
    now = now or datetime.now(timezone.utc)
    rules = db.scalars(select(CoinRewardRule).where(CoinRewardRule.event_type == event_type, CoinRewardRule.is_active.is_(True))).all()
    out = []
    for rule in rules:
        if rule.starts_at and now < rule.starts_at or rule.ends_at and now > rule.ends_at:
            continue
        if rule.level and rule.level != level:
            continue
        if rule.min_score is not None and (score is None or score < rule.min_score):
            continue
        if not _activity_matches(rule.required_activity, context):
            continue
        out.append(rule)
    return sorted(out, key=lambda r: (-r.priority, -int(r.amount), r.code))


def _count_since(db: Session, user_id, rule_id, since: datetime) -> int:
    return int(db.scalar(select(func.count()).select_from(CoinRewardEvent).where(
        CoinRewardEvent.user_id == user_id, CoinRewardEvent.rule_id == rule_id, CoinRewardEvent.created_at >= since)) or 0)


def _within_limits(db: Session, user_id, rule: CoinRewardRule, now: datetime) -> bool:
    if not rule.repeatable and _count_since(db, user_id, rule.id, datetime(2000, 1, 1, tzinfo=timezone.utc)) > 0:
        return False
    for period, limit in (("day", rule.daily_limit), ("week", rule.weekly_limit), ("month", rule.monthly_limit)):
        if limit is not None and _count_since(db, user_id, rule.id, period_start(now, period)) >= limit:
            return False
    if rule.max_total is not None:
        paid = int(db.scalar(select(func.coalesce(func.sum(CoinRewardEvent.amount), 0)).where(CoinRewardEvent.user_id == user_id, CoinRewardEvent.rule_id == rule.id)) or 0)
        if paid + int(rule.amount) > rule.max_total:
            return False
    return True


def grant(db: Session, user_id, event_type: str, event_ref: str, *, score: int | None = None, level: str | None = None, context: dict | None = None,
          now: datetime | None = None) -> dict | None:
    """Pays the reward of one verified event; returns {"rule", "amount", "transaction"} or None (no matching rule, limit reached, already paid, wallet not allowed)."""
    if event_type not in config_event_types():
        raise ValueError(f"unknown reward event type {event_type}")
    event_ref = str(event_ref)[:120]
    now = now or datetime.now(timezone.utc)
    if not settings.get_all(db)["wallet_enabled"]:
        return None
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"coin-reward:{user_id}"})
    if db.scalar(select(CoinRewardEvent.id).where(CoinRewardEvent.user_id == user_id, CoinRewardEvent.event_type == event_type, CoinRewardEvent.event_ref == event_ref)):
        return None
    if wallet.get_or_create(db, user_id).status not in wallet.ALLOWED["credit"]:
        return None
    for rule in matching_rules(db, event_type, score=score, level=level, context=context, now=now):
        if not _within_limits(db, user_id, rule, now):
            continue
        amount = int(rule.amount)
        tx, applied = ledger.credit_user(
            db, user_id=user_id, category="EARNED", amount=amount, tx_type="EARN_REWARD", idempotency_key=f"reward:{user_id}:{rule.id}:{event_ref}", related_type="reward_rule",
            related_id=rule.id, description_key=f"reward.{event_type}", meta={"event_ref": event_ref, "rule": rule.code, "event_type": event_type})
        if not applied:
            return None
        try:
            with db.begin_nested():
                db.add(CoinRewardEvent(user_id=user_id, rule_id=rule.id, event_type=event_type, event_ref=event_ref, amount=amount, ledger_transaction_id=tx.id))
        except IntegrityError:  # unreachable behind the advisory lock; the ledger key would already have stopped it
            return None
        notify.reward(db, user_id, amount, config.LABELS_UZ.get(f"reward.{event_type}", "Mukofot"))
        fraud.after_reward(db, user_id, now)
        return {"rule": rule.code, "amount": amount, "transaction": tx.reference}
    return None


def reverse_event(db: Session, user_id, event_type: str, event_ref: str, reason: str) -> dict | None:
    """Takes a paid reward back with a REVERSAL transaction (the ledger refuses it when the VC are no longer there). One reversal per reward; None when nothing was paid."""
    event = db.scalar(select(CoinRewardEvent).where(CoinRewardEvent.user_id == user_id, CoinRewardEvent.event_type == event_type, CoinRewardEvent.event_ref == str(event_ref)[:120]))
    if event is None or event.ledger_transaction_id is None:
        return None
    _, applied = ledger.reverse(db, event.ledger_transaction_id, reason=reason, idempotency_key=f"reward-reversal:{event.id}", description_key="reward_reversal")
    return {"reversed": applied, "amount": int(event.amount)}


def config_event_types() -> tuple:
    from app.models.coin import REWARD_EVENT_TYPES

    return REWARD_EVENT_TYPES


def preview(db: Session, event_type: str, *, score: int | None = None, level: str | None = None, context: dict | None = None) -> dict:
    """Admin 'what would this event pay?' - ignores the per-student limits, changes nothing."""
    rules = matching_rules(db, event_type, score=score, level=level, context=context)
    return {"event_type": event_type, "would_pay": int(rules[0].amount) if rules else 0, "rule": rules[0].code if rules else None, "candidates": [r.code for r in rules]}
