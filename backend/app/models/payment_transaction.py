"""History of every verified payment-provider callback (VIZU Pay webhooks). One row per (provider, provider transaction id, event): a
repeated delivery is recognised and applied only once. Rows are never updated or deleted; an order or user that is removed leaves the row."""

from uuid import UUID

from sqlalchemy import ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class PaymentTransaction(BaseModel):
    __tablename__ = "payment_transactions"
    __table_args__ = (
        UniqueConstraint("provider", "transaction_id", "event_status", name="uq_payment_transactions_event"),
        Index("ix_payment_transactions_order", "order_id"),
    )

    order_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("subscription_orders.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    transaction_id: Mapped[str] = mapped_column(String(255), nullable=False)
    event_status: Mapped[str] = mapped_column(String(12), nullable=False)  # PAID / FAILED / CANCELLED / REFUNDED
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    # APPLIED (order changed) / IGNORED (order already in a final state) / MISMATCH (amount, currency or gateway) / UNKNOWN_ORDER
    result: Mapped[str] = mapped_column(String(20), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
