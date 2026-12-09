from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class StudyGroupLevelAccess(BaseModel):
    """Video-course access of a group member (owner 2026-12-09): the level the group is set to opens for every active student member for the
    level's normal access term (`course_packages.duration_days`). One row per (group, student, level), written when the student joins (or when the
    group is saved), never extended: leaving, pausing, archiving or blocking the group closes the access while the row stays as the record.
    No order is created, nothing is paid (services/study_groups/level_access.py, read by vizu_pay.access.group_levels)."""

    __tablename__ = "study_group_level_access"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", "level", name="uq_study_group_level_access"),
        CheckConstraint("ends_at > starts_at", name="ck_study_group_level_access_window"),
        Index("ix_study_group_level_access_user", "user_id", "ends_at"),
    )

    group_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("study_groups.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    level: Mapped[str] = mapped_column(String(2), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
