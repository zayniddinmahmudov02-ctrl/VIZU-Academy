from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class TelegramLogin(BaseModel):
    """A Telegram account that signs in through the bot (services/auth/telegram_bot_login.py). Deliberately NOT `users.telegram_id`: that column
    is trusted by the Mini App login, which is only as safe as the bot token. One row per Telegram account; `token_hash` / `token_expires_at`
    hold the latest one-time sign-in code (only its hash), NULL once used."""

    __tablename__ = "telegram_logins"
    __table_args__ = (
        UniqueConstraint("telegram_id", name="uq_telegram_logins_telegram_id"),
        UniqueConstraint("user_id", name="uq_telegram_logins_user_id"),
        UniqueConstraint("token_hash", name="uq_telegram_logins_token_hash"),
    )

    telegram_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
