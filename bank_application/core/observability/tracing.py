from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SpanExporter,
)

from core.config import settings


def setup_tracing() -> TracerProvider:
    """
    Инициализирует и регистрирует глобальный провайдер трассировки OpenTelemetry.

    Связывает спаны текущего сервиса с именем микросервиса и окружением,
    настраивает пакетную отправку (BatchSpanProcessor) в консоль или в OTLP-коллектор.

    Returns: Настроенный экземпляр TracerProvider.
    """

    resource = Resource.create(
        {
            "service.name": settings.observability.service_name,
            "deployment.environment.name": settings.logging.environment,
        }
    )
    provider = TracerProvider(resource=resource)

    exporter: SpanExporter
    if settings.observability.console_export:
        exporter = ConsoleSpanExporter()
    else:
        exporter = OTLPSpanExporter(
            endpoint=settings.observability.otlp_endpoint,
            insecure=True,
        )

    provider.add_span_processor(BatchSpanProcessor(exporter))

    trace.set_tracer_provider(provider)

    return provider
