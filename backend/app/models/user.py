from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class User(BaseModel):
    __tablename__ = "users"
    __table_args__ = (
        # one verified owner per phone number (partial: NULL = never verified)
        Index("uq_users_phone_verified_number", "phone_verified_number", unique=True, postgresql_where="phone_verified_number IS NOT NULL"),
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(30),
        default="STUDENT",
        server_default="STUDENT",
        nullable=False,
        index=True,
    )

    last_login: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    is_banned: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
    )

    ban_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    banned_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    suspended_until: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    suspend_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    premium_until: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    trial_used_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    first_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    last_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    phone_number: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    country: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    profile_image: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    preferred_language: Mapped[str] = mapped_column(
        String(10),
        default="de",
        server_default="de",
        nullable=False,
    )

    # Telegram Mini App login (see app/api/auth/router.py's POST
    # /auth/telegram, app/services/auth/service.py's
    # get_or_create_telegram_user) — nullable/unique: a normal
    # email/password account never sets this, a Telegram-originated
    # account is always found again by it (never by email/username,
    # which are synthetic placeholders for that account — see
    # get_or_create_telegram_user's docstring).
    telegram_id: Mapped[int | None] = mapped_column(
        BigInteger,
        unique=True,
        nullable=True,
        index=True,
    )

    # Login identifier of accounts registered with a phone number ("+<digits>",
    # see services/auth/identifier.py). Unique; NULL for e-mail, Telegram and
    # admin-created accounts. Such an account's `email` is an internal
    # placeholder on PHONE_EMAIL_DOMAIN (never mailed), like Telegram's.
    login_phone: Mapped[str | None] = mapped_column(
        String(20),
        unique=True,
        nullable=True,
        index=True,
    )

    # Phone verification (services/verification). `phone_verified_number` = the E.164 number whose ownership was proven (Telegram
    # contact share or SMS code); unique across users (partial index, NULL for everybody who never verified). Existing users stay
    # NULL: nothing is auto-verified. Changing `phone_number` to another number clears all three (services/auth/service.py).
    phone_verified_number: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )
    phone_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    # "sms" | "telegram" | "admin_override"
    phone_verification_method: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    # An admin-created teacher account (Team) must set its own password at the
    # first login; cleared by PUT /users/me/password.
    must_change_password: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
    )

    # Access tokens issued before this moment are rejected (checked in
    # get_current_user). NULL = no restriction.
    tokens_valid_after: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )