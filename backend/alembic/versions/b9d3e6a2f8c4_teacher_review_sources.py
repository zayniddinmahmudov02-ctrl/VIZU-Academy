"""Teacher reviews from groups and from colleagues (owner 2026-12-05): one shared `teacher_reviews` table, three sources.

Additive and non-destructive: every existing review keeps its course and becomes source COURSE.
* `course_id` may now be NULL (a review that belongs to no course);
* new column `source` (COURSE / GROUP / PEER, default COURSE) with CHECKs: COURSE <=> a course is set, and a reviewer is never the reviewed teacher;
* new partial unique index (reviewer, teacher) WHERE course_id IS NULL = one GROUP / PEER review per reviewer and teacher; the existing
  unique (student_id, course_id) still gives one COURSE review per course;
* index (reviewer, created_at) for the per-user write limit.
Downgrade refuses to run while reviews without a course exist (it would have to delete them): remove or convert them first.

Revision ID: b9d3e6a2f8c4
Revises: a8c2d5f1e7b3
Create Date: 2026-12-05
"""

import sqlalchemy as sa
from alembic import op

revision = "b9d3e6a2f8c4"
down_revision = "a8c2d5f1e7b3"
branch_labels = None
depends_on = None

T = "teacher_reviews"


def upgrade() -> None:
    op.add_column(T, sa.Column("source", sa.String(length=8), nullable=False, server_default="COURSE"))
    op.alter_column(T, "course_id", existing_type=sa.dialects.postgresql.UUID(as_uuid=True), nullable=True)
    op.create_check_constraint("ck_teacher_reviews_source", T, "source IN ('COURSE', 'GROUP', 'PEER')")
    op.create_check_constraint("ck_teacher_reviews_source_course", T, "(source = 'COURSE') = (course_id IS NOT NULL)")
    op.create_check_constraint("ck_teacher_reviews_not_self", T, "student_id <> teacher_id")
    op.create_index("ix_teacher_reviews_reviewer", T, ["student_id", "created_at"])
    op.create_index("uq_teacher_reviews_reviewer_teacher_direct", T, ["student_id", "teacher_id"], unique=True,
                    postgresql_where=sa.text("course_id IS NULL"))


def downgrade() -> None:
    if op.get_bind().execute(sa.text("SELECT 1 FROM teacher_reviews WHERE course_id IS NULL LIMIT 1")).first():
        raise RuntimeError("teacher_reviews holds reviews without a course (GROUP / PEER): remove or convert them before downgrading")
    op.drop_index("uq_teacher_reviews_reviewer_teacher_direct", table_name=T)
    op.drop_index("ix_teacher_reviews_reviewer", table_name=T)
    op.drop_constraint("ck_teacher_reviews_not_self", T, type_="check")
    op.drop_constraint("ck_teacher_reviews_source_course", T, type_="check")
    op.drop_constraint("ck_teacher_reviews_source", T, type_="check")
    op.alter_column(T, "course_id", existing_type=sa.dialects.postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_column(T, "source")
