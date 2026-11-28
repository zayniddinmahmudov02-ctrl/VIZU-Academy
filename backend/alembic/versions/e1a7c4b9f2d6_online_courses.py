"""online courses: sale states, lesson count and materials of teacher courses; course link of the Werbung-Banner

Additive only:
* teacher_courses.lesson_count (nullable), sales_closed_at / archived_at (nullable), teacher_materials_allowed (default true)
* advertisements.course_id (nullable FK teacher_courses, SET NULL) — an existing announcement linked to a course keeps every field
* new table teacher_course_materials
Existing rows keep their meaning: no course is closed or archived by the upgrade. Downgrade drops exactly these additions.

Revision ID: e1a7c4b9f2d6
Revises: d8f3a2b6c4e1
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e1a7c4b9f2d6"
down_revision = "d8f3a2b6c4e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("teacher_courses", sa.Column("lesson_count", sa.Integer(), nullable=True))
    op.add_column("teacher_courses", sa.Column("sales_closed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("teacher_courses", sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("teacher_courses", sa.Column("teacher_materials_allowed", sa.Boolean(), nullable=False, server_default="true"))
    op.create_check_constraint("ck_teacher_courses_lesson_count", "teacher_courses",
                               "lesson_count IS NULL OR lesson_count BETWEEN 1 AND 500")

    op.add_column("advertisements", sa.Column("course_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_advertisements_course_id", "advertisements", "teacher_courses", ["course_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_advertisements_course_id", "advertisements", ["course_id"])

    op.create_table(
        "teacher_course_materials",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("course_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("teacher_courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("url", sa.String(1000), nullable=True),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("file_name", sa.String(120), nullable=True),
        sa.Column("file_type", sa.String(10), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.CheckConstraint("kind IN ('file', 'link', 'text')", name="ck_teacher_course_materials_kind"),
    )
    op.create_index("ix_teacher_course_materials_course", "teacher_course_materials", ["course_id", "position"])


def downgrade() -> None:
    op.drop_index("ix_teacher_course_materials_course", table_name="teacher_course_materials")
    op.drop_table("teacher_course_materials")
    op.drop_index("ix_advertisements_course_id", table_name="advertisements")
    op.drop_constraint("fk_advertisements_course_id", "advertisements", type_="foreignkey")
    op.drop_column("advertisements", "course_id")
    op.drop_constraint("ck_teacher_courses_lesson_count", "teacher_courses", type_="check")
    op.drop_column("teacher_courses", "teacher_materials_allowed")
    op.drop_column("teacher_courses", "archived_at")
    op.drop_column("teacher_courses", "sales_closed_at")
    op.drop_column("teacher_courses", "lesson_count")
