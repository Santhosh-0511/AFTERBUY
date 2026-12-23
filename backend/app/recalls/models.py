import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class RecallAlert(Base):
    __tablename__ = "recall_alerts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    purchase_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("purchase_items.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    brand: Mapped[str] = mapped_column(String(120), nullable=False)
    model_number: Mapped[str | None] = mapped_column(String(160), nullable=True)
    recall_title: Mapped[str] = mapped_column(String(300), nullable=False)
    official_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    match_confidence: Mapped[str] = mapped_column(String(30), default="possible", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="OPEN", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
