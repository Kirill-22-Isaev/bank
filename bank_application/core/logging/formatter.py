import datetime
import json
import logging
from typing import Any

from opentelemetry import trace

from core.logging.context import request_id_var


class JSONFormatter(logging.Formatter):
    """
    Форматтер для сериализации записей логов в единый JSON-формат.

    Автоматически обогащает каждый лог контекстом текущего спана OpenTelemetry
    (trace_id, span_id) и локальным request_id из ContextVar для корреляции
    событий в системах мониторинга.
    """

    def __init__(
            self,
            service_name: str,
            environment: str,
            *args,
            **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.service_name = service_name
        self.environment = environment

    def format(self, record: logging.LogRecord) -> str:
        span_context = trace.get_current_span().get_span_context()

        trace_id = (format(span_context.trace_id, "032x") if span_context.is_valid else None)

        span_id = (format(span_context.span_id, "016x") if span_context.is_valid else None)

        log_obj: dict[str, Any] = {
            "timestamp": datetime.datetime.fromtimestamp(
                record.created,
                tz=datetime.UTC,
            ).isoformat(),
            "level": record.levelname,
            "environment": self.environment,
            "service": self.service_name,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
            "trace_id": trace_id,
            "span_id": span_id,
        }

        extra_fields = ("topic", "partition", "offset", "event_id")

        for field in extra_fields:
            if hasattr(record, field):
                log_obj[field] = getattr(record, field)

        if record.exc_info:
            exc_type, exc_value, _ = record.exc_info
            log_obj["exceptions"] = {
                "type": exc_type.__name__ if exc_type is not None else "UnknownException",
                "message": str(exc_value) if exc_value is not None else "",
                "stacktrace": self.formatException(record.exc_info),
            }

        return json.dumps(
            log_obj,
            ensure_ascii=False,
        )
