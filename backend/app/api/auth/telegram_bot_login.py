"""Sign-in through the Telegram bot (services/auth/telegram_bot_login.py). `/link` is called by the bot process only and is guarded by the
shared secret header (no secret configured -> 404, wrong -> 403, constant-time compare); `/preview` and `/exchange` are public by design and
need the one-time code."""

import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging.logger import logger
from app.core.utils import parse_user_agent
from app.db.session import get_db
from app.models.login_history import LoginHistory
from app.schemas.auth.user import Token
from app.services.auth import telegram_bot_login
from app.services.auth.service import issue_token_pair

router = APIRouter(prefix="/auth/telegram-bot", tags=["Authentication"])


class LinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    telegram_id: int = Field(gt=0, le=2**53)
    username: str | None = Field(default=None, max_length=64)
    name: str | None = Field(default=None, max_length=200)


class CodeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=20, max_length=100)


@router.post("/link")
def link(data: LinkRequest, x_vizu_bot_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    secret = settings.TELEGRAM_LOGIN_SECRET
    if not secret:
        raise HTTPException(status_code=404, detail="Not found")
    if not x_vizu_bot_secret or not hmac.compare_digest(x_vizu_bot_secret.encode("utf-8"), secret.encode("utf-8")):
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return telegram_bot_login.request_link(db, data.telegram_id, data.username, data.name)


@router.post("/preview")
def preview(data: CodeRequest, db: Session = Depends(get_db)):
    return {"first_name": telegram_bot_login.preview(db, data.code)}


@router.post("/exchange", response_model=Token)
def exchange(data: CodeRequest, request: Request, db: Session = Depends(get_db)):
    user = telegram_bot_login.redeem(db, data.code)
    user_agent = request.headers.get("user-agent")
    db.add(LoginHistory(user_id=user.id, ip_address=request.client.host if request.client else None, user_agent=user_agent, success=True,
                        **parse_user_agent(user_agent)))
    user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    logger.info("Telegram bot sign-in: user_id=%s", user.id)
    return issue_token_pair(db, user)
