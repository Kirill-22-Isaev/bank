import asyncio
import json
import logging
from collections.abc import (
    Awaitable,
    Callable,
)
from typing import Any

from aiokafka import (
    AIOKafkaConsumer,
    OffsetAndMetadata,
    TopicPartition,
)
from core.logging.context import (
    reset_log_context,
    set_log_context,
)
from core.observability.kafka import extract_kafka_headers
from opentelemetry import trace
from opentelemetry.trace import SpanKind

from account_service.core.config import settings

logger = logging.getLogger(__name__)

MessageHandler = Callable[[dict[str, Any]], Awaitable[None]]


class TransactionConsumer:
    def __init__(
        self,
        handler: MessageHandler,
    ):
        self.handler = handler

        self.consumer = AIOKafkaConsumer(
            settings.kafka.transaction_topic,
            bootstrap_servers=settings.kafka.bootstrap_servers,
            group_id=settings.kafka.transaction_group_id,
            enable_auto_commit=False,
            auto_offset_reset="earliest",
        )

        self.tracer = trace.get_tracer(__name__)

    async def start(self) -> None:
        await self.consumer.start()
        logger.info("Transaction consumer started")

    async def stop(self) -> None:
        await self.consumer.stop()
        logger.info("Transaction consumer stopped")

    async def run(self) -> None:
        async for message in self.consumer:
            context, request_id = extract_kafka_headers(message.headers)

            tokens = set_log_context(request_id=request_id)

            try:
                payload: dict[str, Any] = json.loads(message.value.decode("utf-8"))

                with self.tracer.start_as_current_span(
                    "process_transaction_command",
                    context=context,
                    kind=SpanKind.CONSUMER,
                ):
                    await self.handler(payload)

                await self.consumer.commit(
                    {
                        TopicPartition(
                            topic=message.topic,
                            partition=message.partition,
                        ): OffsetAndMetadata(
                            offset=message.offset + 1,
                            metadata="",
                        ),
                    }
                )

                logger.info(
                    "Transaction message processed",
                    extra={
                        "topic": message.topic,
                        "partition": message.partition,
                        "offset": message.offset,
                    },
                )

            except asyncio.CancelledError:
                raise

            except Exception:
                logger.exception(
                    "Failed to process transaction message",
                    extra={
                        "topic": message.topic,
                        "partition": message.partition,
                        "offset": message.offset,
                    },
                )
                raise

            finally:
                reset_log_context(tokens)
