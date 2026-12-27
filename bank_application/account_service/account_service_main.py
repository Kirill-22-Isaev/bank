import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import (
    asynccontextmanager,
    suppress,
)

from fastapi import FastAPI
from opentelemetry.sdk.trace import TracerProvider

from core.middleware.request_context import RequestContextMiddleware
from account_service.consumers.transaction_consumer import TransactionConsumer
from account_service.core.config import settings
from account_service.core.db import db_helper
from core.logging.logging import setup_logging
from core.observability.instrumentations import (
    instrument_fastapi,
    instrument_httpx,
    instrument_sqlalchemy,
)
from core.observability.tracing import setup_tracing

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    provider: TracerProvider = setup_tracing(
        logging_config=settings.logging,
        observability_config=settings.observability,
    )

    setup_logging(
        logging_config=settings.logging,
        observability_config=settings.observability,
    )

    instrument_httpx()
    instrument_sqlalchemy(db_helper.engine)

    consumer: TransactionConsumer | None = None
    consumer_task: asyncio.Task[None] | None = None

    try:
        handler = app.state.transaction_handler  # TODO: написать реальный хэндлер

        active_consumer = TransactionConsumer(handler=handler)
        consumer = active_consumer

        await active_consumer.start()

        consumer_task = asyncio.create_task(
            active_consumer.run(),
            name="transaction-consumer",
        )

        logger.info("Account Service started")

        yield

    finally:
        if consumer_task is not None:
            consumer_task.cancel()

            with suppress(asyncio.CancelledError, Exception):
                await consumer_task

        if consumer is not None:
            await consumer.stop()

        provider.force_flush()
        provider.shutdown()

        await db_helper.engine.dispose()

        logger.info("Account Service stopped")


app = FastAPI(
    title="Account Service",
    lifespan=lifespan,
)
app.add_middleware(RequestContextMiddleware)

instrument_fastapi(app)
