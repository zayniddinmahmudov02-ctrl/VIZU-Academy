"""E-books: level books of the "VIZU-Books Javoni" shelf (`media_books.access_type = 'COURSE'`).

A COURSE book has a level (A1–C1), no price and no preview; it opens for students who have that level's course. Changes on `media_books` only, no data is touched:
* `ck_media_books_access` now allows 'COURSE';
* `ck_media_books_paid_price` lets COURSE books have no price;
* new `ck_media_books_course_level` (a COURSE book needs a level) and the partial unique index `uq_media_books_course_level` (one book per level on the shelf).
Downgrade restores the old checks and drops the index; it stops with a clear error while COURSE books exist (they would violate the old check): archive or delete
them first, with a backup.

Revision ID: e5b7c9d1f3a2
Revises: d1f6a3c9e8b2
Create Date: 2026-12-23
"""

import sqlalchemy as sa
from alembic import op

revision = "e5b7c9d1f3a2"
down_revision = "d1f6a3c9e8b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_media_books_access", "media_books", type_="check")
    op.drop_constraint("ck_media_books_paid_price", "media_books", type_="check")
    op.create_check_constraint("ck_media_books_access", "media_books", "access_type IN ('FREE','PAID','COURSE')")
    op.create_check_constraint("ck_media_books_paid_price", "media_books", "access_type IN ('FREE','COURSE') OR price IS NOT NULL")
    op.create_check_constraint("ck_media_books_course_level", "media_books", "access_type <> 'COURSE' OR level IS NOT NULL")
    op.create_index("uq_media_books_course_level", "media_books", ["level"], unique=True, postgresql_where=sa.text("access_type = 'COURSE'"))


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT count(*) FROM media_books WHERE access_type = 'COURSE'")).scalar():
        raise RuntimeError("Downgrade stopped: COURSE books exist in media_books. Back them up, then delete or convert them first.")
    op.drop_index("uq_media_books_course_level", table_name="media_books")
    op.drop_constraint("ck_media_books_course_level", "media_books", type_="check")
    op.drop_constraint("ck_media_books_paid_price", "media_books", type_="check")
    op.drop_constraint("ck_media_books_access", "media_books", type_="check")
    op.create_check_constraint("ck_media_books_access", "media_books", "access_type IN ('FREE','PAID')")
    op.create_check_constraint("ck_media_books_paid_price", "media_books", "access_type = 'FREE' OR price IS NOT NULL")
