"""Phone verification for the signed-in user (Telegram contact share or SMS code). Thin router: every rule is in services/verification.
Authorization: `get_current_user_unverified_ok` on every endpoint; a user only ever starts / verifies / reads their OWN challenges (there is no user id or
challenge id in any path or body). Errors are UPPER_SNAKE codes: PHONE_INVALID 422, INVALID_CHANNEL 422, PHONE_MISMATCH_LOGIN 422,
CHANNEL_UNAVAILABLE 409, ALREADY_VERIFIED 409, PHONE_ALREADY_VERIFIED 409, RESEND_COOLDOWN / RATE_LIMITED / TOO_MANY_ATTEMPTS 429,
CODE_INVALID / CODE_EXPIRED / NO_PENDING_CHALLENGE 400, SMS_SEND_FAILED 502."""

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user_unverified_ok
from app.core.client_ip import client_ip
from app.db.session import get_db
from app.models.user import User
from app.services.verification import service

router = APIRouter(prefix="/auth/phone-verification", tags=["Phone verification"])


class PhoneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: str = Field(min_length=7, max_length=32)


class StartIn(PhoneIn):
    channel: Literal["telegram", "sms"]


class VerifyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=6)


@router.post("/start")
def start(data: StartIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user_unverified_ok)):
    return service.start(db, user, data.channel, data.phone, client_ip(request))


@router.post("/telegram/start")
def start_telegram(data: PhoneIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user_unverified_ok)):
    return service.start(db, user, "telegram", data.phone, client_ip(request))


@router.post("/sms/start")
def start_sms(data: PhoneIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user_unverified_ok)):
    return service.start(db, user, "sms", data.phone, client_ip(request))


@router.post("/verify")
def verify(data: VerifyIn, db: Session = Depends(get_db), user: User = Depends(get_current_user_unverified_ok)):
    return service.verify_code(db, user, data.code)


@router.post("/resend")
def resend(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user_unverified_ok)):
    return service.resend(db, user, client_ip(request))


@router.get("/status")
def status(db: Session = Depends(get_db), user: User = Depends(get_current_user_unverified_ok)):
    return service.status(db, user)
