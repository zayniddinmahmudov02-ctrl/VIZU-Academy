"""Admin -> Authentication -> Verification. Read of the counters: staff with admin-panel access (`require_admin_panel_access`). Everything else
(settings, user lists, challenges, audit, overrides, provider health, delivery check, the override itself): SUPER_ADMIN only
(`require_super_admin`). No endpoint returns an OTP, a token, a provider secret or an unmasked number; the health and delivery checks never
send an SMS or a Telegram message."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_admin_panel_access, require_super_admin
from app.core.client_ip import client_ip
from app.db.session import get_db
from app.models.user import User
from app.services.verification import admin as service

router = APIRouter(prefix="/admin/phone-verification", tags=["Admin - Phone verification"])


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    telegram_enabled: bool | None = None
    sms_enabled: bool | None = None
    default_channel: str | None = None
    resend_cooldown_seconds: int | None = Field(default=None, ge=1, le=100000)
    expiry_seconds: int | None = Field(default=None, ge=1, le=100000)
    max_attempts: int | None = Field(default=None, ge=1, le=100000)
    max_sms_per_phone_per_hour: int | None = Field(default=None, ge=1, le=100000)
    max_starts_per_user_per_hour: int | None = Field(default=None, ge=1, le=100000)
    max_starts_per_ip_per_hour: int | None = Field(default=None, ge=1, le=100000)
    required_actions: list[str] | None = Field(default=None, max_length=10)


class OverrideIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=500)


@router.get("/overview")
def overview(db: Session = Depends(get_db), admin: User = Depends(require_admin_panel_access)):
    return service.overview(db)


@router.put("/settings")
def update_settings(data: SettingsIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return service.update_settings(db, admin, data.model_dump(exclude_none=True), client_ip(request))


@router.get("/users")
def users(
    status: str = Query("all", max_length=12),
    q: str | None = Query(None, max_length=80),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0, le=100000),
    db: Session = Depends(get_db),
    admin: User = Depends(require_super_admin),
):
    return service.list_users(db, status, q, limit, offset)


@router.get("/challenges")
def challenges(
    limit: int = Query(50, ge=1, le=200),
    only_problems: bool = Query(False),
    status: str | None = Query(None, max_length=16),
    db: Session = Depends(get_db),
    admin: User = Depends(require_super_admin),
):
    return service.recent_challenges(db, limit, only_problems, status)


@router.get("/audit")
def audit(limit: int = Query(100, ge=1, le=300), db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return service.audit_records(db, limit)


@router.get("/overrides")
def overrides(limit: int = Query(100, ge=1, le=300), db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return service.override_records(db, limit)


@router.get("/health")
def health(db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return service.provider_health(db)


@router.post("/delivery/refresh")
def refresh_delivery(db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return service.refresh_delivery(db)


@router.post("/users/{user_id}/override")
def override(user_id: UUID, data: OverrideIn, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    return service.override(db, admin, user_id, data.reason, client_ip(request))
