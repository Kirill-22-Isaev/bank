import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from account_service.models import OutboxEvent


async def create_outbox_event_repository(
    aggregate_id: uuid.UUID,
    correlation_id: uuid.UUID,
    event_type: str,
    payload: dict[str, Any],
    session: AsyncSession,
) -> OutboxEvent:
    db_outbox_event = OutboxEvent(
        aggregate_id=aggregate_id,
        correlation_id=correlation_id,
        event_type=event_type,
        payload=payload,
    )

    session.add(db_outbox_event)
    await session.flush()

    return db_outbox_event
