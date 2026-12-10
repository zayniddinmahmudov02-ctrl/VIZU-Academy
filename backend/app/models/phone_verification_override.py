from uuid import UUID

from sqlalchemy import Index, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class PhoneVerificationOverride(BaseModel):
    """Append-only record of a manual phone verification by a super admin (services/verification/admin.py:override).

    No foreign keys on purpose: the record must survive the deletion of the user or the admin. A database trigger (migration d5a1f7c3e9b2)
    refuses UPDATE, DELETE and TRUNCATE; the application only ever inserts. `phone_masked` is the masked number, `reason` the written
    justification (>= 10 characters)."""

    __tablename__ = "phone_verification_overrides"
    __table_args__ = (Index("ix_pv_overrides_user", "user_id", "created_at"),)

    admin_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    phone_masked: Mapped[str] = mapped_column(String(24), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
