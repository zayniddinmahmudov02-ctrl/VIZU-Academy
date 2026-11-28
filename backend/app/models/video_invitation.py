"""Shareable invitation links to one video room (services/video_rooms/invitations.py). The link token is never stored: only a random nonce
(the token is HMAC(SECRET_KEY, nonce), so the host can copy the link again) and the token's SHA-256 for the lookup. Invitees are the
accounts that accepted a link; one row per invitation and user."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class VideoRoomInvitation(BaseModel):
    __tablename__ = "video_room_invitations"
    __table_args__ = (
        CheckConstraint("max_participants IS NULL OR max_participants BETWEEN 1 AND 500", name="ck_video_room_invitations_max"),
        UniqueConstraint("token_hash", name="uq_video_room_invitations_token"),
        Index("ix_video_room_invitations_room", "room_id"),
        Index("ix_video_room_invitations_creator", "created_by"),
    )

    room_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("video_rooms.id", ondelete="CASCADE"), nullable=False)
    created_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    nonce: Mapped[str] = mapped_column(String(64), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    max_participants: Mapped[int | None] = mapped_column(Integer, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    room = relationship("VideoRoom", lazy="joined")
    creator = relationship("User", foreign_keys=[created_by], lazy="joined")


class VideoRoomInvitee(BaseModel):
    __tablename__ = "video_room_invitees"
    __table_args__ = (
        UniqueConstraint("invitation_id", "user_id", name="uq_video_room_invitee"),
        Index("ix_video_room_invitees_user", "user_id"),
    )

    invitation_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("video_room_invitations.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user = relationship("User", foreign_keys=[user_id], lazy="joined")
