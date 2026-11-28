"""Payment provider events + video lesson invitation links.

Additive only: new tables `payment_transactions` (verified provider callbacks, unique per provider / transaction id / event), and
`video_room_invitations` + `video_room_invitees` (shareable links to one video room; the token is never stored, only its hash). No
existing table or row changes.

Downgrade: drops the three new tables (their rows are lost; orders, rooms and access are untouched).

Revision ID: d8f3a2b6c4e1
Revises: c7f4a1e9d3b2
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "d8f3a2b6c4e1"
down_revision: Union[str, Sequence[str], None] = "c7f4a1e9d3b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

UUID = postgresql.UUID(as_uuid=True)


def _base() -> list:
    return [sa.Column("id", UUID, primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]


def upgrade() -> None:
    op.create_table(
        "payment_transactions",
        *_base(),
        sa.Column("order_id", UUID, sa.ForeignKey("subscription_orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("transaction_id", sa.String(255), nullable=False),
        sa.Column("event_status", sa.String(12), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(10), nullable=False),
        sa.Column("result", sa.String(20), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.UniqueConstraint("provider", "transaction_id", "event_status", name="uq_payment_transactions_event"),
    )
    op.create_index("ix_payment_transactions_order", "payment_transactions", ["order_id"])

    op.create_table(
        "video_room_invitations",
        *_base(),
        sa.Column("room_id", UUID, sa.ForeignKey("video_rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("nonce", sa.String(64), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("max_participants", sa.Integer(), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by", UUID, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.CheckConstraint("max_participants IS NULL OR max_participants BETWEEN 1 AND 500", name="ck_video_room_invitations_max"),
        sa.UniqueConstraint("token_hash", name="uq_video_room_invitations_token"),
    )
    op.create_index("ix_video_room_invitations_room", "video_room_invitations", ["room_id"])
    op.create_index("ix_video_room_invitations_creator", "video_room_invitations", ["created_by"])

    op.create_table(
        "video_room_invitees",
        *_base(),
        sa.Column("invitation_id", UUID, sa.ForeignKey("video_room_invitations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("invitation_id", "user_id", name="uq_video_room_invitee"),
    )
    op.create_index("ix_video_room_invitees_user", "video_room_invitees", ["user_id"])


def downgrade() -> None:
    op.drop_table("video_room_invitees")
    op.drop_table("video_room_invitations")
    op.drop_table("payment_transactions")
