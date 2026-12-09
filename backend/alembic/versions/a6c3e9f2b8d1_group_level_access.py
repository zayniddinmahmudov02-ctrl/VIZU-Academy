"""Group video-course access: table `study_group_level_access` (owner, 2026-12-09: the level a group is set to opens for all its students for the usual term).

Additive: one new table, no change to existing ones, no data written (the existing members are granted by `app.scripts.group_level_access` plan / apply).
One row per (group, student, level) with the access window; the access rule reads it together with the live membership and group status.
Downgrade drops the table (the access it recorded disappears; nothing else depends on it).

Revision ID: a6c3e9f2b8d1
Revises: d9a3f6b1c8e2
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a6c3e9f2b8d1"
down_revision = "d9a3f6b1c8e2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "study_group_level_access",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("level", sa.String(length=2), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("ends_at > starts_at", name="ck_study_group_level_access_window"),
        sa.ForeignKeyConstraint(["group_id"], ["study_groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("group_id", "user_id", "level", name="uq_study_group_level_access"),
    )
    op.create_index("ix_study_group_level_access_user", "study_group_level_access", ["user_id", "ends_at"])


def downgrade() -> None:
    op.drop_index("ix_study_group_level_access_user", table_name="study_group_level_access")
    op.drop_table("study_group_level_access")
