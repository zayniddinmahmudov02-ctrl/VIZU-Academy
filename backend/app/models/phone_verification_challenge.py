from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class PhoneVerificationChallenge(BaseModel):
    """One attempt to prove that a user controls a phone number (services/verification).

    channel "sms": `code_hash` = HMAC of the 6-digit OTP (never the code). channel "telegram": `token_hash` = HMAC of the one-time deep-link
    token, `telegram_user_id` = the Telegram account that opened the link (set once, never changed). Only one challenge per user is
    "pending"; a new one marks the older ones "superseded". Status: pending | verified | expired | failed | superseded | send_failed.
    The phone is stored in E.164; admin screens show it masked. Rows are kept as the audit history (no personal data besides the phone)."""

    __tablename__ = "phone_verification_challenges"
    __table_args__ = (
        Index("ix_pv_challenges_user_status", "user_id", "status"),
        Index("ix_pv_challenges_phone_created", "phone", "created_at"),
        Index("uq_pv_challenges_token_hash", "token_hash", unique=True, postgresql_where="token_hash IS NOT NULL"),
    )

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    channel: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending", server_default="pending")
    code_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telegram_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    resend_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    provider_reference: Mapped[str | None] = mapped_column(String(100), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # what the SMS provider reported for the message (pending | delivered | failed | unknown), filled when an admin checks delivery
    delivery_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    delivery_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
