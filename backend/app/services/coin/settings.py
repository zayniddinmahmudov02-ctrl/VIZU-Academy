"""Feature settings of the economy and the cash-out gate.

* One JSON row per key in `coin_feature_settings`; a missing / invalid row means the (closed) default from config.SETTINGS, so a bad row can never open anything.
* Cash-out is open only when ALL of this holds (`cashout_status`): the server master lock (core/config.py COIN_CASHOUT_ALLOWED), the admin flag `cashout_enabled`, no maintenance
  mode, inside the start / end window, a configured exchange rate, limits, payout methods, at least one withdrawable VC category, and the readiness checklist completed.
  Live payouts additionally need COIN_LIVE_PAYOUT_ALLOWED and `cashout_live_payout_enabled`.
* `cashout_enabled` / `cashout_live_payout_enabled` can only be turned ON by `activate_cashout` / `activate_live_payout`: super admin + the high-risk permission + a complete
  readiness checklist + the typed confirmation phrase + a reason. Turning them OFF is always allowed (the safe direction)."""

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.core.security.roles import UserRole
from app.models.coin import CoinAdminPermission, CoinExchangeRate, CoinFeatureSetting
from app.services.coin import audit, config


def _valid(key: str, value) -> bool:
    _, kind, lo, hi, _ = config.SETTINGS[key]
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool) and lo <= value <= hi
    if kind == "str":
        return isinstance(value, str) and len(value) <= hi
    if kind == "strlist":
        return isinstance(value, list) and len(value) <= 20 and all(isinstance(x, str) and 1 <= len(x.strip()) <= hi for x in value)
    if kind == "iso":
        if not isinstance(value, str):
            return False
        return value == "" or _parse_iso(value) is not None
    return False


def _parse_iso(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _clean(value):
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return [x.strip() for x in value]
    return value


def get_all(db: Session) -> dict:
    out = dict(config.DEFAULTS)
    for row in db.execute(select(CoinFeatureSetting)).scalars():
        if row.key in config.SETTINGS and _valid(row.key, row.value):
            out[row.key] = _clean(row.value)
    return out


def describe(db: Session) -> list[dict]:
    values = get_all(db)
    items = []
    for key, (default, kind, lo, hi, text) in config.SETTINGS.items():
        item = {"key": key, "value": values[key], "default": default, "kind": kind, "description": text, "guarded": key in config.GUARDED_KEYS}
        if kind == "int":
            item.update(min=lo, max=hi)
        items.append(item)
    return items


def _write(db: Session, actor_id, values: dict) -> None:
    existing = {r.key: r for r in db.execute(select(CoinFeatureSetting).where(CoinFeatureSetting.key.in_(list(values)))).scalars()}
    for key, value in values.items():
        row = existing.get(key)
        if row is None:
            db.add(CoinFeatureSetting(key=key, value=_clean(value), updated_by=actor_id))
        else:
            row.value, row.updated_by = _clean(value), actor_id


def update(db: Session, actor, values: dict, ip: str | None = None) -> list[dict]:
    """Super admin only (the router's dependency). Unknown keys, invalid values and the two guarded flags are refused before anything is written; one audit row records the change."""
    for key, value in values.items():
        if key not in config.SETTINGS:
            raise HTTPException(422, f"SETTING_UNKNOWN: {key}")
        if key in config.GUARDED_KEYS and value is not False:
            raise HTTPException(403, "USE_ACTIVATION_ENDPOINT")
        if not _valid(key, value):
            raise HTTPException(422, f"SETTING_INVALID: {key}")
    if any(k.startswith("readiness_") and v is True for k, v in values.items()):
        require_permission(db, actor, config.PERM_CASHOUT_ACTIVATE)  # confirming a legal / operational prerequisite is itself a high-risk statement
    current = get_all(db)
    before = {k: current[k] for k in values}
    _write(db, actor.id, values)
    audit.record(db, actor_id=actor.id, action="settings_update", entity="settings", before=before, after=_without_secrets(values), ip=ip)
    db.commit()
    return describe(db)


def _without_secrets(values: dict) -> dict:
    return {k: ("(text)" if isinstance(v, str) and len(v) > 80 else v) for k, v in values.items()}


# ---- exchange rate ------------------------------------------------------------------------------------------------------------------------------------------------------------


def current_rate(db: Session):
    """UZS per VC in force now, or None while no rate is set (cash-out stays closed)."""
    row = db.scalar(select(CoinExchangeRate).where(CoinExchangeRate.effective_from <= datetime.now(timezone.utc)).order_by(CoinExchangeRate.effective_from.desc()).limit(1))
    return row.uzs_per_vc if row is not None else None


# ---- permissions ----------------------------------------------------------------------------------------------------------------------------------------------------------------


def has_permission(db: Session, user, permission: str) -> bool:
    """The economy's high-risk permissions: a SUPER_ADMIN role AND an explicit row. No role carries them on its own."""
    if getattr(user, "role", None) != UserRole.SUPER_ADMIN:
        return False
    return db.scalar(select(CoinAdminPermission.id).where(CoinAdminPermission.user_id == user.id, CoinAdminPermission.permission == permission)) is not None


def require_permission(db: Session, user, permission: str) -> None:
    if not has_permission(db, user, permission):
        raise HTTPException(403, "ECONOMY_PERMISSION_REQUIRED")


# ---- the cash-out gate ------------------------------------------------------------------------------------------------------------------------------------------------------


def config_gaps(db: Session, values: dict | None = None) -> list[str]:
    """What is still missing before cash-out may be activated (empty = complete)."""
    s = values or get_all(db)
    gaps = [f"readiness_{key}" for key, _ in config.READINESS if not s.get(f"readiness_{key}")]
    if current_rate(db) is None:
        gaps.append("exchange_rate")
    if not (s["cashout_min_vc"] > 0 and s["cashout_max_vc"] >= s["cashout_min_vc"]):
        gaps.append("min_max_limits")
    if s["cashout_daily_limit_vc"] <= 0 or s["cashout_monthly_limit_vc"] <= 0:
        gaps.append("period_limits")
    if not s["cashout_payout_methods"]:
        gaps.append("payout_methods")
    if not (s["cashout_allow_earned"] or s["cashout_allow_purchased"] or s["cashout_allow_promotional"]):
        gaps.append("withdrawable_category")
    if not s["cashout_terms"]:
        gaps.append("terms")
    if not s["cashout_processing_time"]:
        gaps.append("processing_time")
    return gaps


def cashout_status(db: Session, now: datetime | None = None) -> dict:
    """`open` is the single answer every cash-out endpoint relies on. `reasons` lists why it is closed (admin view only; students get a generic message)."""
    s = get_all(db)
    now = now or datetime.now(timezone.utc)
    reasons = []
    if not app_settings.COIN_CASHOUT_ALLOWED:
        reasons.append("server_lock")
    if not s["cashout_enabled"]:
        reasons.append("flag_off")
    if s["cashout_maintenance"]:
        reasons.append("maintenance")
    start, end = (_parse_iso(s[k]) if s[k] else None for k in ("cashout_starts_at", "cashout_ends_at"))
    if (start and now < start) or (end and now > end):
        reasons.append("outside_window")
    reasons += [f"missing:{g}" for g in config_gaps(db, s)]
    live = bool(app_settings.COIN_LIVE_PAYOUT_ALLOWED and s["cashout_live_payout_enabled"])
    return {"open": not reasons, "live_payout": live and not reasons, "reasons": reasons, "server_lock": bool(app_settings.COIN_CASHOUT_ALLOWED),
            "live_server_lock": bool(app_settings.COIN_LIVE_PAYOUT_ALLOWED)}


def readiness(db: Session) -> dict:
    s = get_all(db)
    return {"items": [{"key": k, "text": t, "done": bool(s[f"readiness_{k}"])} for k, t in config.READINESS], "gaps": config_gaps(db, s),
            "implemented": True, "enabled": bool(s["cashout_enabled"]), "live_payout_enabled": bool(s["cashout_live_payout_enabled"]),
            "server_lock": bool(app_settings.COIN_CASHOUT_ALLOWED), "live_server_lock": bool(app_settings.COIN_LIVE_PAYOUT_ALLOWED)}


def activate_cashout(db: Session, actor, confirm: str, reason: str, ip: str | None = None) -> dict:
    require_permission(db, actor, config.PERM_CASHOUT_ACTIVATE)
    if confirm != config.CONFIRM_CASHOUT:
        raise HTTPException(422, "CONFIRMATION_PHRASE_MISMATCH")
    if not reason or len(reason.strip()) < 10:
        raise HTTPException(422, "REASON_REQUIRED")
    if not app_settings.COIN_CASHOUT_ALLOWED:
        raise HTTPException(409, "CASHOUT_SERVER_LOCK_CLOSED")
    gaps = config_gaps(db)
    if gaps:
        raise HTTPException(409, "CASHOUT_PREREQUISITES_INCOMPLETE: " + ",".join(gaps))
    _write(db, actor.id, {"cashout_enabled": True})
    audit.record(db, actor_id=actor.id, action="cashout_activated", entity="settings", before={"cashout_enabled": False}, after={"cashout_enabled": True}, reason=reason, ip=ip)
    db.commit()
    return cashout_status(db)


def activate_live_payout(db: Session, actor, confirm: str, reason: str, ip: str | None = None) -> dict:
    require_permission(db, actor, config.PERM_CASHOUT_ACTIVATE)
    if confirm != config.CONFIRM_LIVE_PAYOUT:
        raise HTTPException(422, "CONFIRMATION_PHRASE_MISMATCH")
    if not reason or len(reason.strip()) < 10:
        raise HTTPException(422, "REASON_REQUIRED")
    if not app_settings.COIN_LIVE_PAYOUT_ALLOWED:
        raise HTTPException(409, "LIVE_PAYOUT_SERVER_LOCK_CLOSED")
    if not cashout_status(db)["open"]:
        raise HTTPException(409, "CASHOUT_NOT_OPEN")
    _write(db, actor.id, {"cashout_live_payout_enabled": True})
    audit.record(db, actor_id=actor.id, action="live_payout_activated", entity="settings", before={"cashout_live_payout_enabled": False},
                 after={"cashout_live_payout_enabled": True}, reason=reason, ip=ip)
    db.commit()
    return cashout_status(db)


def deactivate_cashout(db: Session, actor, reason: str, ip: str | None = None) -> dict:
    """Closing is the safe direction: any super admin may do it, no permission or phrase needed."""
    _write(db, actor.id, {"cashout_enabled": False, "cashout_live_payout_enabled": False})
    audit.record(db, actor_id=actor.id, action="cashout_deactivated", entity="settings", after={"cashout_enabled": False, "cashout_live_payout_enabled": False}, reason=reason, ip=ip)
    db.commit()
    return cashout_status(db)


def set_exchange_rate(db: Session, actor, uzs_per_vc, note: str | None, ip: str | None = None):
    from decimal import Decimal, InvalidOperation

    try:
        value = Decimal(str(uzs_per_vc))
    except InvalidOperation:
        raise HTTPException(422, "RATE_INVALID") from None
    if value <= 0 or value > Decimal("1000000") or value.as_tuple().exponent < -4:
        raise HTTPException(422, "RATE_INVALID")
    previous = current_rate(db)
    row = CoinExchangeRate(uzs_per_vc=value, note=(note or "")[:300] or None, created_by=actor.id)
    db.add(row)
    audit.record(db, actor_id=actor.id, action="exchange_rate_set", entity="exchange_rate", before={"uzs_per_vc": str(previous) if previous is not None else None},
                 after={"uzs_per_vc": str(value)}, reason=note, ip=ip)
    db.commit()
    return row
