from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

LINK_EXTERNAL = "EXTERNAL"
LINK_INTERNAL = "INTERNAL"
LINK_TYPES = (LINK_EXTERNAL, LINK_INTERNAL)

EVENT_IMPRESSION = "impression"
EVENT_CLICK = "click"
ALL_EVENTS = {EVENT_IMPRESSION, EVENT_CLICK}


class Advertisement(BaseModel):
    """A dashboard "Werbung-Banner", managed in the admin panel.

    The image is a URL produced by the existing media-library upload
    (`/uploads/images/...`) — never base64 in the database. Of all
    advertisements that are active and inside their date range, the one
    with the HIGHEST `priority` is shown (ties: most recently updated)."""

    __tablename__ = "advertisements"

    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # EXTERNAL: target_url (validated http(s)); INTERNAL: a student page from
    # app.services.student_routes (key + whitelisted params), no target_url
    link_type: Mapped[str] = mapped_column(String(20), nullable=False, default=LINK_EXTERNAL, server_default=LINK_EXTERNAL)
    target_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    internal_route: Mapped[str | None] = mapped_column(String(60), nullable=True)
    internal_params: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    cta_text: Mapped[str] = mapped_column(String(60), nullable=False, default="Mehr erfahren", server_default="Mehr erfahren")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false", index=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # a course announcement linked to an online course (Admin → Online Kurslar): while that course is on sale the banner opens it;
    # otherwise the link fields above apply unchanged
    course_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teacher_courses.id", ondelete="SET NULL"), nullable=True, index=True
    )


class AdvertisementEvent(BaseModel):
    """One real impression or click. `user_id` is set for impressions (the
    dashboard is authenticated); clicks arrive as a plain browser navigation
    to the redirect endpoint, so they are attributed via `client_hash` (a
    hash of IP + user agent — no raw personal data) for de-duplication."""

    __tablename__ = "advertisement_events"
    __table_args__ = (Index("ix_advertisement_events_created_at", "created_at"),)

    advertisement_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advertisements.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    user_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    client_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
