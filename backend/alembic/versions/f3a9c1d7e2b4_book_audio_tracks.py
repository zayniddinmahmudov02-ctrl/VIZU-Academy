"""Audio tracks of Bibliothek books: media_book_tracks (one new table, nothing else is touched).

Downgrade drops the table (the tracks' rows are lost; the audio files stay in private storage).

Revision ID: f3a9c1d7e2b4
Revises: e4b7a1c9d3f5
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f3a9c1d7e2b4"
down_revision = "e4b7a1c9d3f5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "media_book_tracks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("book_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("media_books.id", ondelete="CASCADE", name="fk_media_book_tracks_book_id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("file_key", sa.String(300), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_media_book_tracks_book_id", "media_book_tracks", ["book_id"])


def downgrade() -> None:
    op.drop_index("ix_media_book_tracks_book_id", table_name="media_book_tracks")
    op.drop_table("media_book_tracks")
