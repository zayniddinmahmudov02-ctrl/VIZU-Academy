"""The only entry points the rest of the platform uses to pay rewards. Each call runs in the CALLER'S transaction inside a savepoint: if the reward fails for any reason the
savepoint is rolled back, the problem is logged and the lesson / test / game flow carries on untouched (a missed reward is never worth a broken learning flow).

Call these only AFTER the server has verified the event; never pass a client-reported score."""

import logging
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.services.coin import rewards

logger = logging.getLogger(__name__)


def fire(db: Session, user_id, event_type: str, event_ref: str, *, score: int | None = None, level: str | None = None, context: dict | None = None) -> dict | None:
    try:
        with db.begin_nested():
            return rewards.grant(db, user_id, event_type, event_ref, score=score, level=level, context=context)
    except Exception:  # noqa: BLE001
        logger.exception("coin reward %s (%s) failed for user %s", event_type, event_ref, user_id)
        return None


def lesson_level(db: Session, lesson_id) -> str | None:
    """Course level (A1..C1) of a lesson, for the rules that are level specific."""
    from sqlalchemy import select

    from app.models.course import Course
    from app.models.lesson import Lesson
    from app.models.module import Module

    try:
        return db.scalar(select(Course.level).join(Module, Module.course_id == Course.id).join(Lesson, Lesson.module_id == Module.id).where(Lesson.id == lesson_id))
    except Exception:  # noqa: BLE001
        logger.exception("coin: level of lesson %s unknown", lesson_id)
        return None


def lesson_completed(db: Session, user_id, lesson_id, level: str | None = None) -> None:
    fire(db, user_id, "lesson_completed", f"lesson:{lesson_id}", level=level)


def test_completed(db: Session, user_id, ref: str, score: int | None, level: str | None = None, *, first_attempt: bool = False) -> None:
    """Graded test (lesson skill test, Multilevel / Goethe attempt). `score` = server-computed percent 0..100."""
    fire(db, user_id, "test_completed", ref, score=score, level=level)
    if score is not None and score >= 100:
        fire(db, user_id, "test_perfect", ref)
    if first_attempt and score is not None:
        fire(db, user_id, "test_first_attempt_pass", ref, score=score)


def crossword_room_completed(db: Session, user_id, attempt_id, room_number: int, all_rooms_done: bool) -> None:
    fire(db, user_id, "crossword_room_completed", f"crossword:{attempt_id}", context={"room": room_number})
    if all_rooms_done:
        fire(db, user_id, "crossword_completed", f"crossword-all:{user_id}")


def battle_victory(db: Session, user_id, match_id, mode: str) -> None:
    fire(db, user_id, "battle_victory", f"battle:{match_id}", context={"mode": mode})


def medal_earned(db: Session, user_id, medal_key: str) -> None:
    fire(db, user_id, "medal_earned", f"medal:{medal_key}", context={"medal": medal_key})


def course_completed(db: Session, user_id, level: str) -> None:
    fire(db, user_id, "course_completed", f"course:{level}", level=level)


def streak(db: Session, user_id, streak_days: int, today: date) -> None:
    """Learning streak reached 7 / 30 (or a multiple): the event reference carries the streak's first day, so a new streak after a break pays again."""
    start = today - timedelta(days=streak_days - 1)
    if streak_days >= 7 and streak_days % 7 == 0:
        fire(db, user_id, "streak_7", f"streak7:{start.isoformat()}:{streak_days}")
    if streak_days >= 30 and streak_days % 30 == 0:
        fire(db, user_id, "streak_30", f"streak30:{start.isoformat()}:{streak_days}")


def learning_streak(db: Session, user_id) -> None:
    """Kept for the existing call sites. Since the official economy (2026-12-07) the 7-day streak bonus belongs to the DAILY LOGIN streak (services/coin/activity.py:daily_visit),
    so a learning-streak milestone no longer pays - otherwise one week would be rewarded twice."""
    return None


def checkers_match(db: Session, user_id, match_id) -> None:
    """A finished RATED Shashka match (the caller checked rated + a normal finish): paid to both players for completing it, win or lose."""
    fire(db, user_id, "checkers_match_completed", f"checkers:{match_id}")


def battle_match(db: Session, user_id, match_id, mode: str) -> None:
    """A finished VIZU Battle match against a human opponent (the caller checked it was officially completed), win, loss or draw."""
    fire(db, user_id, "battle_match_completed", f"battlematch:{match_id}", context={"mode": mode})


def modelltest_completed(db: Session, user_id, ref: str, score: int | None = None) -> None:
    """A submitted Modelltest attempt whose required sections are done (the caller verified that on the server)."""
    fire(db, user_id, "modelltest_completed", ref, score=score)


def dialog_completed(db: Session, user_id, topic_id) -> dict | None:
    """A finished VIZU Dialog topic (the engine completed the session on the server). One reward per student and topic: the event reference is the topic, so repeating
    the same dialogue pays nothing more (the rule `dialog_completed` carries the amount, 10 VC). Returns {"rule", "amount", "transaction"} or None."""
    return fire(db, user_id, "dialog_completed", f"dialog:{topic_id}")


def order_reward_event(order) -> str | None:
    """Which purchase reward an APPROVED order earns: Mock Test products -> `mock_purchased`; courses (Angebote packages, My Teacher courses) -> `course_purchased`.
    Nothing for manual grants (0 UZS), VC-paid orders (no real money came in) or anything else."""
    from app.services.vizu_pay import offers
    from app.services.vizu_pay import plans as plan_config

    if (order.gateway or "") in (plan_config.GATEWAY_ADMIN_GRANT, "vizu_coin") or int(order.final_amount or 0) <= 0:
        return None
    if order.plan in (offers.ML_PREMIUM_PLAN, offers.GA1_PLAN, offers.GA2_PLAN):
        return "mock_purchased"
    if order.plan == offers.TEACHER_COURSE_PLAN or offers.is_offer(order.plan):
        return "course_purchased"
    return None


def order_approved(db: Session, order) -> None:
    """Called when an order became APPROVED through the existing payment flow (lifecycle.activate). Once per order (event reference = the order id)."""
    event = order_reward_event(order)
    if event:
        fire(db, order.user_id, event, f"order:{order.id}", context={"plan": order.plan})


def order_refunded(db: Session, order, reason: str | None) -> None:
    """A refunded order takes its purchase reward back by a REVERSAL transaction (setting `refund_reverses_purchase_reward`); when the VC were already spent the reversal is
    refused by the ledger (never a negative balance), logged, and staff can correct it with an admin debit."""
    from app.services.coin import rewards, settings

    event = order_reward_event(order)
    if not event or not settings.get_all(db)["refund_reverses_purchase_reward"]:
        return
    try:
        with db.begin_nested():
            rewards.reverse_event(db, order.user_id, event, f"order:{order.id}", (reason or "Xarid qaytarildi")[:250])
    except Exception:  # noqa: BLE001
        logger.warning("coin: purchase reward of order %s could not be reversed (VC already spent?)", order.id, exc_info=True)


def now() -> datetime:  # tiny seam for tests
    return datetime.now().astimezone()
