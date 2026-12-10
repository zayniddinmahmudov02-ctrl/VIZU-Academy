"""Telegram webhook receiver for phone verification. Public by design (Telegram calls it) and therefore guarded by the shared secret that
Telegram echoes in the X-Telegram-Bot-Api-Secret-Token header (set with setWebhook `secret_token`): no secret configured -> 404, wrong
secret -> 403 (constant-time compare). Always answers 200 for an accepted call so Telegram does not retry; all rules (private chat, own
contact, one-time challenge, matching number) are in services/verification/telegram_bot.py. This backend never registers the webhook itself."""

import hmac

from fastapi import APIRouter, Body, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.services.verification import telegram_bot

router = APIRouter(prefix="/telegram", tags=["Phone verification"])


@router.post("/verification-webhook")
def verification_webhook(
    update: dict = Body(...),
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    secret = settings.TELEGRAM_WEBHOOK_SECRET
    if not secret:
        raise HTTPException(status_code=404, detail="Not found")
    if not x_telegram_bot_api_secret_token or not hmac.compare_digest(x_telegram_bot_api_secret_token, secret):
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    telegram_bot.handle_update(db, update, telegram_bot.BotApi())
    return {"ok": True}
