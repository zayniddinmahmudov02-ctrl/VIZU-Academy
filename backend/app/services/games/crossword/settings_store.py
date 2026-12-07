"""Admin-tunable crossword values: one JSON row per key in `crossword_settings`; a missing or invalid row means the default from config.SETTINGS,
so a bad row can never break the game."""

import json
import time
from collections import deque

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.crossword import CrosswordSetting
from app.services.games.crossword import config


def _valid(key: str, value) -> bool:
    _, kind, lo, hi, _ = config.SETTINGS[key]
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool) and lo <= value <= hi
    if kind == "str":
        return isinstance(value, str) and lo <= len(value.strip()) <= hi
    return value in lo  # choice: the allowed values are in `lo`


def get_all(db: Session) -> dict:
    out = dict(config.DEFAULTS)
    for row in db.execute(select(CrosswordSetting)).scalars():
        if row.key in config.SETTINGS and _valid(row.key, row.value):
            out[row.key] = row.value.strip() if isinstance(row.value, str) else row.value
    return out


def describe(db: Session) -> list[dict]:
    values = get_all(db)
    out = []
    for key, (default, kind, lo, hi, text) in config.SETTINGS.items():
        item = {"key": key, "value": values[key], "default": default, "kind": kind, "description": text}
        if kind in ("int", "str"):
            item.update(min=lo, max=hi)
        elif kind == "choice":
            item["choices"] = list(lo)
        out.append(item)
    return out


def update(db: Session, actor, values: dict) -> list[dict]:
    """Super Admin only (the router's dependency). Unknown keys and invalid values are rejected before anything is written."""
    for key, value in values.items():
        if key not in config.SETTINGS:
            raise HTTPException(422, f"SETTING_UNKNOWN: {key}")
        if not _valid(key, value):
            raise HTTPException(422, f"SETTING_INVALID: {key}")
    existing = {r.key: r for r in db.execute(select(CrosswordSetting).where(CrosswordSetting.key.in_(list(values)))).scalars()}
    for key, value in values.items():
        clean = value.strip() if isinstance(value, str) else value
        row = existing.get(key)
        if row is None:
            db.add(CrosswordSetting(key=key, value=clean, updated_by=actor.id))
        else:
            row.value, row.updated_by = clean, actor.id
    db.add(AuditLog(actor_id=str(actor.id), action="crossword_settings_update", details=json.dumps(values, ensure_ascii=False)))
    db.commit()
    return describe(db)


_hits: dict[tuple, deque] = {}


def throttle(user_id, bucket: str) -> None:
    """Per-user, per-bucket request limit (in memory, like the other games): TOO_MANY_REQUESTS (429) when exceeded."""
    limit, window = config.THROTTLE[bucket]
    now = time.monotonic()
    q = _hits.setdefault((user_id, bucket), deque())
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "TOO_MANY_REQUESTS")
    q.append(now)
    if len(_hits) > 5000:
        for key in [k for k, v in _hits.items() if not v or now - v[-1] > window][:2500]:
            _hits.pop(key, None)
