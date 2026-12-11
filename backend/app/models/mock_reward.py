from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

PRODUCT_GOETHE_A1 = "GOETHE_A1"  # the Goethe A1 Modelltests (provider GOETHE, level A1)
PRODUCT_GOETHE_A2 = "GOETHE_A2"  # the Goethe A2 Modelltests (provider GOETHE, level A2)
PRODUCT_MULTILEVEL = "MULTILEVEL"  # the "Multilevel B1–C1" Modelltests (one level for B1, B2 and C1)
PRODUCTS = (PRODUCT_GOETHE_A1, PRODUCT_GOETHE_A2, PRODUCT_MULTILEVEL)
COURSE_LEVELS = ("A1", "A2", "B1", "B2", "C1")

STATUS_ACTIVE = "ACTIVE"
STATUS_REVOKED = "REVOKED"
SOURCE_AUTO = "AUTO"  # the medal was awarded (or re-checked) and the course is complete
SOURCE_BACKFILL = "BACKFILL"  # the reviewed backfill plan (app/scripts/mock_rewards_backfill.py, Admin → Backfill)
SOURCE_ADMIN = "ADMIN"  # a Super Admin granted it by hand (reason required)
SOURCES = (SOURCE_AUTO, SOURCE_BACKFILL, SOURCE_ADMIN)
REWARD_TYPE_COURSE_COMPLETION = "COURSE_COMPLETION"

ACTION_GRANTED = "GRANTED"
ACTION_REVOKED = "REVOKED"
ACTION_REGRANTED = "REGRANTED"


class MockRewardRule(BaseModel):
    """Per course level: which medal unlocks which Mock Modelltest product. Seeded DISABLED (migration): nothing is granted until a
    Super Admin enables a rule (Admin → Achievements → Mock-Belohnungen). `enabled_at` is the moment it was switched on: students whose
    course was already finished before that moment only get the reward through the reviewed backfill (unless `grant_existing`)."""

    __tablename__ = "mock_reward_rules"
    __table_args__ = (
        CheckConstraint("course_level IN ('A1','A2','B1','B2','C1')", name="ck_mock_reward_rules_level"),
        CheckConstraint("product IS NULL OR product IN ('GOETHE_A1','GOETHE_A2','MULTILEVEL')", name="ck_mock_reward_rules_product"),
    )

    course_level: Mapped[str] = mapped_column(String(2), nullable=False, unique=True)
    achievement_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("achievements.id", ondelete="SET NULL"), nullable=True, index=True)
    product: Mapped[str | None] = mapped_column(String(20), nullable=True)  # NULL = no Modelltests exist for this level yet
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    grant_existing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    enabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_days: Mapped[int | None] = mapped_column(Integer, nullable=True)  # expiry policy: NULL = permanent (default)
    updated_by_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class MockRewardEntitlement(BaseModel):
    """One free Mock Modelltest access of one student for one completed course level ("Free Course Completion Reward"). Unique per
    (user, level): a repeated medal event, a parallel request or a re-run of the backfill can never create a second one. A revoked row
    stays (history) and is never re-granted automatically — only a Super Admin can re-activate it. Unlimited when `expires_at` is NULL.
    `product` is the snapshot of the rule at grant time. Never a payment: no order, no receipt, no price."""

    __tablename__ = "mock_reward_entitlements"
    __table_args__ = (
        UniqueConstraint("user_id", "course_level", name="uq_mock_reward_user_level"),
        CheckConstraint("course_level IN ('A1','A2','B1','B2','C1')", name="ck_mock_reward_ent_level"),
        CheckConstraint("status IN ('ACTIVE','REVOKED')", name="ck_mock_reward_ent_status"),
        CheckConstraint("source IN ('AUTO','BACKFILL','ADMIN')", name="ck_mock_reward_ent_source"),
        CheckConstraint("product IS NULL OR product IN ('GOETHE_A1','GOETHE_A2','MULTILEVEL')", name="ck_mock_reward_ent_product"),
        Index("ix_mock_reward_ent_product_status", "product", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("achievements.id", ondelete="SET NULL"), nullable=True, index=True)
    course_level: Mapped[str] = mapped_column(String(2), nullable=False)
    reward_type: Mapped[str] = mapped_column(String(30), nullable=False, default=REWARD_TYPE_COURSE_COMPLETION, server_default=REWARD_TYPE_COURSE_COMPLETION)
    product: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default=STATUS_ACTIVE, server_default=STATUS_ACTIVE)
    source: Mapped[str] = mapped_column(String(10), nullable=False, default=SOURCE_AUTO, server_default=SOURCE_AUTO)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    granted_by_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")


class MockRewardEvent(BaseModel):
    """Reward history (grant / revoke / re-grant by whom, why). Rows are only ever added."""

    __tablename__ = "mock_reward_events"
    __table_args__ = (Index("ix_mock_reward_events_ent", "entitlement_id", "created_at"),)

    entitlement_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("mock_reward_entitlements.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    source: Mapped[str] = mapped_column(String(10), nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
