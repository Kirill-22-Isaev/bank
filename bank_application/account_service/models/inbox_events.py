import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from account_service.models.base import Base


class InboxEvent(Base):
    event_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
        unique=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
