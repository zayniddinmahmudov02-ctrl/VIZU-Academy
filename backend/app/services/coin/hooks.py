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
    """After a learning activity was credited: if the Lernserie reached a reward milestone (7 / 30 days, multiples), pay it. Never raises."""
    try:
        from app.services import learning_activity as la

        tz = la.resolve_tz(None)
        days = la.summary(db, user_id)["streak_days"]
        if days >= 7:
            streak(db, user_id, days, datetime.now(tz).date())
    except Exception:  # noqa: BLE001
        logger.exception("coin streak check failed for user %s", user_id)


def now() -> datetime:  # tiny seam for tests
    return datetime.now().astimezone()
