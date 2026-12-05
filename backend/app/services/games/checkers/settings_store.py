"""Admin-tunable VIZU Dame values (clock, reconnect time, Elo K, ...). Stored as integers in `checkers_settings`; a missing row means the default from
config.SETTINGS; every stored value is clamped to its allowed range when read, so a bad row can never break a game."""

import json

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.checkers import CheckersSetting
from app.services.games.checkers import config


def get_all(db: Session) -> dict[str, int]:
    out = dict(config.DEFAULTS)
    for row in db.execute(select(CheckersSetting)).scalars():
        if row.key in config.SETTINGS:
            _, lo, hi, _ = config.SETTINGS[row.key]
            out[row.key] = max(lo, min(hi, row.value))
    return out


def describe(db: Session) -> list[dict]:
    values = get_all(db)
    return [{"key": k, "value": values[k], "default": d, "min": lo, "max": hi, "description": text} for k, (d, lo, hi, text) in config.SETTINGS.items()]


def update(db: Session, actor, values: dict[str, int]) -> list[dict]:
    """Super Admin only (the router's dependency). Unknown keys and out-of-range values are rejected before anything is written."""
    for key, value in values.items():
        if key not in config.SETTINGS:
            raise HTTPException(422, f"SETTING_UNKNOWN: {key}")
        _, lo, hi, _ = config.SETTINGS[key]
        if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
            raise HTTPException(422, f"SETTING_OUT_OF_RANGE: {key} must be between {lo} and {hi}")
    existing = {r.key: r for r in db.execute(select(CheckersSetting).where(CheckersSetting.key.in_(list(values)))).scalars()}
    for key, value in values.items():
        row = existing.get(key)
        if row is None:
            db.add(CheckersSetting(key=key, value=value, updated_by=actor.id))
        else:
            row.value, row.updated_by = value, actor.id
    db.add(AuditLog(actor_id=str(actor.id), action="checkers_settings_update", details=json.dumps(values)))
    db.commit()
    return describe(db)
