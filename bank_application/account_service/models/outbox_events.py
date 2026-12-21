import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Index,
    String,
    text,
    DateTime,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from account_service.models.base import Base


class OutboxEvent(Base):
    __table_args__ = (
        Index(
            "ix_outbox_unpublished",
            "created_at",
            postgresql_where=text("published_at IS NULL"),
        ),
        CheckConstraint("retry_count >= 0", name="nonnegative_retry_count"),
    )

    aggregate_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False
    )  # идентификатор агрегата, который породил событие
    correlation_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False
    )  # идентификатор бизнес-процесса, проходящего через несколько сервисов.
    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    retry_count: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    next_retry_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_error: Mapped[str | None] = mapped_column(nullable=True)
