"""Admin-editable phone-verification settings (app_settings key "phone_verification"). The code holds the defaults; a row stores only what a
super admin changed. A channel is *available* only when it is switched on here AND configured on the server (SMS provider / Telegram bot)."""

from dataclasses import asdict, dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings as env
from app.models.app_setting import AppSetting
from app.services.verification import providers

KEY = "phone_verification"
CHANNELS = ("telegram", "sms")
# Sensitive operations a super admin may declare as "verified phone required". Only the helper `ensure_verified_for` enforces them; the
# call sites are added per business rule (docs/VIZU_PHONE_VERIFICATION.md), so ticking one here does not block anything by itself yet.
PROTECTABLE_ACTIONS = ("phone_change", "account_recovery", "wallet", "payment")
COOLDOWN_RANGE = (30, 600)
EXPIRY_RANGE = (120, 900)


@dataclass
class VerificationSettings:
    telegram_enabled: bool = True
    sms_enabled: bool = True
    default_channel: str = "sms"
    resend_cooldown_seconds: int = 60
    expiry_seconds: int = 300
    required_actions: list[str] = field(default_factory=list)

    def public(self) -> dict:
        return asdict(self)


def load(db: Session) -> VerificationSettings:
    row = db.scalar(select(AppSetting).where(AppSetting.key == KEY))
    data = dict(row.value) if row is not None and isinstance(row.value, dict) else {}
    out = VerificationSettings()
    for name in ("telegram_enabled", "sms_enabled"):
        if isinstance(data.get(name), bool):
            setattr(out, name, data[name])
    if data.get("default_channel") in CHANNELS:
        out.default_channel = data["default_channel"]
    for name, (low, high) in (("resend_cooldown_seconds", COOLDOWN_RANGE), ("expiry_seconds", EXPIRY_RANGE)):
        value = data.get(name)
        if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
            setattr(out, name, value)
    if isinstance(data.get("required_actions"), list):
        out.required_actions = [a for a in data["required_actions"] if a in PROTECTABLE_ACTIONS]
    return out


def save(db: Session, values: VerificationSettings, admin_id) -> VerificationSettings:
    row = db.scalar(select(AppSetting).where(AppSetting.key == KEY))
    if row is None:
        row = AppSetting(key=KEY, value=values.public(), updated_by=admin_id)
        db.add(row)
    else:
        row.value = values.public()
        row.updated_by = admin_id
    db.commit()
    return values


def telegram_configured() -> bool:
    return bool(env.TELEGRAM_BOT_TOKEN and env.TELEGRAM_BOT_USERNAME and env.TELEGRAM_WEBHOOK_SECRET)


def sms_configured() -> bool:
    return providers.get_provider() is not None


def available_channels(cfg: VerificationSettings) -> list[str]:
    out = []
    if cfg.telegram_enabled and telegram_configured():
        out.append("telegram")
    if cfg.sms_enabled and sms_configured():
        out.append("sms")
    return out


def default_channel(cfg: VerificationSettings) -> str | None:
    available = available_channels(cfg)
    if cfg.default_channel in available:
        return cfg.default_channel
    return available[0] if available else None
