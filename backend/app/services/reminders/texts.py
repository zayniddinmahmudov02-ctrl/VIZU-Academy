"""The messages live in app/data/reminder_texts.json (Uzbek + a short German phrase), at least 7 per kind, used in turn."""

import json
from functools import lru_cache
from pathlib import Path

TEXTS_PATH = Path(__file__).resolve().parents[2] / "data" / "reminder_texts.json"
# the pictures of the notification: frontend/public/reminders/ (scripts/generate-reminder-art.mjs)
BADGE = "/reminders/badge.png"


@lru_cache
def load() -> dict:
    return json.loads(TEXTS_PATH.read_text(encoding="utf-8"))


def next_index(kind: str, last: int | None, seed: int) -> int:
    """The message after the last one of this kind, so the same text never comes twice in a row; the first one differs per student."""
    count = len(load()[kind]["bodies"])
    return seed % count if last is None else (last + 1) % count


def payload(kind: str, index: int, url: str) -> dict:
    entry = load()[kind]
    return {
        "title": entry["title"],
        "body": entry["bodies"][index % len(entry["bodies"])],
        "icon": f"/reminders/{kind}.png",
        "image": f"/reminders/{kind}-big.png",
        "badge": BADGE,
        "url": url,
        "tag": f"vizu-reminder-{kind}",
    }


def test_payload() -> dict:
    entry = load()["test"]
    return {
        "title": entry["title"],
        "body": entry["body"],
        "icon": "/reminders/kurs.png",
        "image": "/reminders/kurs-big.png",
        "badge": BADGE,
        "url": "/settings#eslatmalar",
        "tag": "vizu-reminder-test",
    }
