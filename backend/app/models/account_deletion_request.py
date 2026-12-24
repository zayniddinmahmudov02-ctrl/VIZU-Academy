"""Account deletion requests (Google Play: in-app and public web way to ask for the deletion of an account and its data).

A row is a REQUEST; nothing is deleted when it is created. The owner's team checks it and runs `app/scripts/account_deletion.py`
(plan -> backup -> `apply --confirm <plan id>`), which anonymises the account. `user_id` is set for a request sent from a logged-in
app / web session, empty for the public form (`identifier` = what the person typed, checked by hand before anything happens)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"
STATUS_REJECTED = "rejected"


class AccountDeletionRequest(BaseModel):
    __tablename__ = "account_deletion_requests"

    user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(10), nullable=False)  # "app" | "web"
    identifier: Mapped[str | None] = mapped_column(String(255), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default=STATUS_PENDING, server_default=STATUS_PENDING, index=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processed_by_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
