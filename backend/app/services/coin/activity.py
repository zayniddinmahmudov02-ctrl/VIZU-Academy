"""Server-side activity trackers of the official VC economy. The browser only REPORTS (a word, a play position, a page); every number that earns VC is derived here:

* daily login + 7-day streak: the server's Tashkent calendar day, one row per student (`login/streak`);
* dictionary: DISTINCT valid words (`dict_word` rows), 1 VC unit per 10 words, progress persists (`dict_total`);
* music / films / lesson videos: the credited seconds only grow when the reported position advances AT MOST as fast as real time passes (`trusted_seconds`), reports further
  apart than `max_gap` credit nothing (a resume after a pause or a seek), so seeking to the end, pausing, a fast clock or two tabs can never be worth more than real playback;
* books: a page counts as read only when it stayed open for `book_page_min_seconds` before the reader moved on; at least N distinct pages (rule threshold) pay once per book.

Every function runs in the CALLER'S transaction, never raises into the host request (`guard`) and pays through `hooks.fire` (savepoint, idempotent per event reference)."""

import logging
import math
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.coin import CoinActivityProgress
from app.services.coin import fraud, hooks, settings

logger = logging.getLogger(__name__)
TASHKENT = timezone(timedelta(hours=5))

MUSIC_UNIT_SECONDS = 600  # 10 minutes of listening = one reward unit
DICTIONARY_UNIT_WORDS = 10
MAX_GAP = {"song": 45, "film": 90, "video": 90}  # seconds between two reports that still count as continuous playback
MAX_BOOK_PAGES = 5000


def guard(db: Session, label: str, fn, *args, **kwargs):
    """Runs a tracker in a savepoint; a tracker problem is logged and never breaks the lesson / player / dictionary request."""
    try:
        with db.begin_nested():
            return fn(db, *args, **kwargs)
    except Exception:  # noqa: BLE001
        logger.exception("coin tracker %s failed", label)
        return None


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def trusted_seconds(old_position: int | None, new_position: int, last_report_at: datetime | None, now: datetime, max_gap: int) -> int:
    """Seconds of real playback between two reports (pure). Nothing when there is no earlier report, the position did not advance, or the reports are further apart than
    `max_gap` (pause / seek / closed tab); never more than the real time that passed."""
    if old_position is None or last_report_at is None:
        return 0
    advance = int(new_position) - int(old_position)
    elapsed = (_aware(now) - _aware(last_report_at)).total_seconds()
    if advance <= 0 or elapsed <= 0 or elapsed > max_gap:
        return 0
    return int(min(advance, math.floor(elapsed + 0.5)))


def _progress(db: Session, user_id, kind: str, item_key: str) -> CoinActivityProgress:
    """The (locked) progress row of one student and item; created on first use."""
    item_key = str(item_key)[:100]
    db.execute(pg_insert(CoinActivityProgress).values(user_id=user_id, kind=kind, item_key=item_key).on_conflict_do_nothing(constraint="uq_coin_activity_progress_item"))
    return db.scalars(select(CoinActivityProgress).where(CoinActivityProgress.user_id == user_id, CoinActivityProgress.kind == kind,
                                                         CoinActivityProgress.item_key == item_key).with_for_update()).one()


def _units(db: Session, user_id, event_type: str, ref_prefix: str, row: CoinActivityProgress, units: int) -> None:
    """Pays every reward unit that is due and not yet booked (one event reference per unit, so a retry never pays twice)."""
    while row.units_paid < units:
        row.units_paid += 1
        hooks.fire(db, user_id, event_type, f"{ref_prefix}:{row.units_paid}")


# ---- what students see: the published reward table and their own progress -------------------------------------------------------------------------------------------------

def reward_table(db: Session) -> list[dict]:
    """The reward table for the "Qanday ishlaydi?" tab, straight from the admin-managed rules (one line per event type; an inactive rule is shown as not open yet)."""
    from app.models.coin import CoinRewardRule
    from app.services.coin import config

    rules = db.scalars(select(CoinRewardRule).where(CoinRewardRule.event_type.in_(config.OFFICIAL_REWARD_ORDER))).all()
    best: dict[str, CoinRewardRule] = {}
    for r in sorted(rules, key=lambda r: (not r.is_active, -r.priority, -int(r.amount), r.code)):
        best.setdefault(r.event_type, r)
    return [{"event_type": et, "label": config.LABELS_UZ.get(f"reward.{et}", et), "amount": int(r.amount), "amount_uzs": config.uzs(int(r.amount)), "is_active": bool(r.is_active),
             "daily_limit": r.daily_limit, "monthly_limit": r.monthly_limit, "min_score": r.min_score, "repeatable": bool(r.repeatable)}
            for et in config.OFFICIAL_REWARD_ORDER if (r := best.get(et)) is not None]


def progress_summary(db: Session, user_id) -> dict:
    """The student's progress toward the next progress-based rewards (read only)."""
    def value(kind: str, key: str) -> int:
        return int(db.scalar(select(CoinActivityProgress.value).where(CoinActivityProgress.user_id == user_id, CoinActivityProgress.kind == kind, CoinActivityProgress.item_key == key)) or 0)

    words, seconds = value("dict_total", "words"), value("music", "all")
    return {"streak": streak_state(db, user_id), "dictionary": {"words": words, "next_in": DICTIONARY_UNIT_WORDS - words % DICTIONARY_UNIT_WORDS},
            "music": {"seconds": seconds, "next_in_seconds": MUSIC_UNIT_SECONDS - seconds % MUSIC_UNIT_SECONDS}}


# ---- daily login + streak ------------------------------------------------------------------------------------------------------------------------------------------------------

def tashkent_day(now: datetime | None = None) -> date:
    return (now or datetime.now(timezone.utc)).astimezone(TASHKENT).date()


def daily_visit(db: Session, user_id, now: datetime | None = None) -> dict:
    """First visit of the Tashkent calendar day: 2 VC (rule), and the 7th consecutive day also the streak bonus (rule `streak_7`, paid again for every further full week).
    A missed calendar day resets the streak; a refresh or a second login the same day changes nothing."""
    day = tashkent_day(now)
    row = _progress(db, user_id, "login", "streak")
    data = dict(row.data or {})
    last = data.get("last_day")
    if last == day.isoformat():
        return {"day": day.isoformat(), "streak": int(row.value), "new_day": False}
    yesterday = (day - timedelta(days=1)).isoformat()
    row.value = int(row.value) + 1 if last == yesterday else 1
    data.update(last_day=day.isoformat(), best=max(int(data.get("best", 0)), int(row.value)))
    row.data = data
    hooks.fire(db, user_id, "daily_login", f"login:{day.isoformat()}")
    if row.value % 7 == 0:
        hooks.fire(db, user_id, "streak_7", f"streak7:{day.isoformat()}")
    return {"day": day.isoformat(), "streak": int(row.value), "new_day": True}


def streak_state(db: Session, user_id, now: datetime | None = None) -> dict:
    """Read only: the current streak (0 once a whole day was missed) and whether today's visit is already counted."""
    row = db.scalar(select(CoinActivityProgress).where(CoinActivityProgress.user_id == user_id, CoinActivityProgress.kind == "login", CoinActivityProgress.item_key == "streak"))
    day = tashkent_day(now)
    last = (row.data or {}).get("last_day") if row else None
    if not row or last not in (day.isoformat(), (day - timedelta(days=1)).isoformat()):
        return {"streak": 0, "today_counted": False, "next_bonus_in": 7}
    return {"streak": int(row.value), "today_counted": last == day.isoformat(), "next_bonus_in": 7 - int(row.value) % 7}


# ---- dictionary ----------------------------------------------------------------------------------------------------------------------------------------------------------------

def dictionary_word(db: Session, user_id, word: str) -> None:
    """One VALID vocabulary word the student looked up. Repeated words, empty queries and bursts are ignored; every 10 distinct words book one reward unit."""
    key = (word or "").strip().lower()[:100]
    if not key:
        return
    per_minute = settings.get_all(db)["dictionary_words_per_minute"]
    try:
        fraud.throttle(user_id, "dictionary_word", per_minute, 60)
    except Exception:  # noqa: BLE001  rate limited: the word simply does not count
        return
    inserted = db.execute(pg_insert(CoinActivityProgress).values(user_id=user_id, kind="dict_word", item_key=key, value=1)
                          .on_conflict_do_nothing(constraint="uq_coin_activity_progress_item").returning(CoinActivityProgress.id)).first()
    if inserted is None:  # already counted
        return
    total = _progress(db, user_id, "dict_total", "words")
    total.value = int(total.value) + 1
    _units(db, user_id, "dictionary_words", "dict", total, int(total.value) // DICTIONARY_UNIT_WORDS)


# ---- music -----------------------------------------------------------------------------------------------------------------------------------------------------------------------

def listen_beat(db: Session, user_id, song_id, position: int, now: datetime | None = None) -> dict:
    """A play-position report of the student's single music stream (one row for ALL songs: two tabs / two songs never add up to more than the real time).
    Every full 10 minutes of credited listening pays one unit of the `music_listening` rule."""
    now = now or datetime.now(timezone.utc)
    row = _progress(db, user_id, "music", "all")
    data = dict(row.data or {})
    credit = trusted_seconds(row.last_position, position, row.last_report_at, now, MAX_GAP["song"]) if data.get("item") == str(song_id) else 0
    row.value = int(row.value) + credit
    row.last_position, row.last_report_at = max(0, int(position)), now
    row.data = {**data, "item": str(song_id)}
    _units(db, user_id, "music_listening", "music", row, int(row.value) // MUSIC_UNIT_SECONDS)
    return {"credited_seconds": int(row.value), "units_paid": int(row.units_paid), "next_unit_in": MUSIC_UNIT_SECONDS - int(row.value) % MUSIC_UNIT_SECONDS}


# ---- films + lesson videos -------------------------------------------------------------------------------------------------------------------------------------------------------

def _watch(db: Session, user_id, kind: str, item_key: str, position: int, duration_seconds: int | None, event_type: str, ref: str, now: datetime) -> int | None:
    """Credits trusted playback seconds and, once the watched share reaches the rule's threshold (rule `min_score` = percent), pays the item once. Returns the percent."""
    row = _progress(db, user_id, kind, item_key)
    row.value = int(row.value) + trusted_seconds(row.last_position, position, row.last_report_at, now, MAX_GAP["film" if kind == "film" else "video"])
    row.last_position, row.last_report_at = max(0, int(position)), now
    if not duration_seconds or duration_seconds <= 0:
        return None
    percent = min(100, int(row.value) * 100 // int(duration_seconds))
    if percent >= 50 and row.units_paid == 0:
        result = hooks.fire(db, user_id, event_type, ref, score=percent)
        if result is not None:
            row.units_paid = 1
    return percent


def film_report(db: Session, user_id, film_id, position: int, duration_seconds: int | None, now: datetime | None = None) -> int | None:
    return _watch(db, user_id, "film", str(film_id), position, duration_seconds, "movie_completed", f"movie:{film_id}", now or datetime.now(timezone.utc))


def video_lesson_report(db: Session, user_id, video_id, position: int, duration_seconds: int | None, now: datetime | None = None) -> int | None:
    return _watch(db, user_id, "video", str(video_id), position, duration_seconds, "video_lesson_watched", f"video:{video_id}", now or datetime.now(timezone.utc))


# ---- books ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

def book_report(db: Session, user_id, book_id, page: int, page_count: int | None, now: datetime | None = None) -> int:
    """The reader is on `page`. The page it just LEFT counts as read when it stayed open long enough; the book pays once when enough distinct pages were read."""
    now = now or datetime.now(timezone.utc)
    row = _progress(db, user_id, "book", str(book_id))
    data = dict(row.data or {})
    pages = set(int(p) for p in data.get("pages", []))
    page = max(0, int(page))
    if row.last_position is not None and page != row.last_position:
        arrived = data.get("arrived_at")
        held = (now - datetime.fromisoformat(arrived)).total_seconds() if arrived else 0
        left = int(row.last_position)
        if held >= settings.get_all(db)["book_page_min_seconds"] and 1 <= left <= (page_count or MAX_BOOK_PAGES) and len(pages) < MAX_BOOK_PAGES:
            pages.add(left)
    if row.last_position is None or page != row.last_position:
        data["arrived_at"] = now.isoformat()
    row.last_position, row.last_report_at = page, now
    row.value = len(pages)
    row.data = {**data, "pages": sorted(pages)}
    if row.units_paid == 0 and len(pages) >= 1:
        if hooks.fire(db, user_id, "book_read", f"book:{book_id}", score=min(100, len(pages))) is not None:
            row.units_paid = 1
    return len(pages)
