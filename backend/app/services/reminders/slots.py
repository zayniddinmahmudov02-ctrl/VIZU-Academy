"""The daily schedule: five slots in the student's own time zone."""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

KINDS = ("kurs", "wortschatz", "media")


@dataclass(frozen=True)
class Slot:
    key: str
    kind: str
    default: str


SLOTS = (
    Slot("kurs_1", "kurs", "08:00"),
    Slot("wortschatz_1", "wortschatz", "12:00"),
    Slot("kurs_2", "kurs", "16:00"),
    Slot("wortschatz_2", "wortschatz", "19:00"),
    Slot("media_1", "media", "21:00"),
)
SLOT_KEYS = tuple(s.key for s in SLOTS)
DEFAULT_TIMEZONE = "Asia/Tashkent"
# a reminder that could not go out on time (restart, deploy) is still sent within this window, later it is dropped
CATCH_UP = timedelta(minutes=30)
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
# the pages a tap opens (frontend route app/(dashboard)/erinnerung/[kind])
URLS = {kind: f"/erinnerung/{kind}" for kind in KINDS}


def valid_zone(name: str) -> bool:
    if not name or len(name) > 64:
        return False
    try:
        ZoneInfo(name)
    except (KeyError, ValueError, OSError):
        return False
    return True


def zone(name: str) -> ZoneInfo:
    return ZoneInfo(name if valid_zone(name) else DEFAULT_TIMEZONE)


def slot_time(slot: Slot, times: dict) -> str:
    value = (times or {}).get(slot.key)
    return value if isinstance(value, str) and TIME_RE.match(value) else slot.default


def due_slots(now: datetime, tz_name: str, times: dict, kinds: set[str], active_since: datetime | None) -> list[tuple[Slot, date]]:
    """(slot, local date) pairs whose time passed within CATCH_UP before `now` (aware). Yesterday is looked at too, for a slot just before midnight."""
    tz = zone(tz_name)
    today = now.astimezone(tz).date()
    due: list[tuple[Slot, date]] = []
    for slot in SLOTS:
        if slot.kind not in kinds:
            continue
        hour, minute = (int(p) for p in slot_time(slot, times).split(":"))
        for day in (today - timedelta(days=1), today):
            at = datetime.combine(day, time(hour, minute), tz)
            if timedelta(0) <= now - at < CATCH_UP and (active_since is None or at >= active_since):
                due.append((slot, day))
    return due
