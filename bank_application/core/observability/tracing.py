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

from core.config import (
    LoggingConfig,
    ObservabilityConfig,
)


def setup_tracing(
    logging_config: LoggingConfig,
    observability_config: ObservabilityConfig,
) -> TracerProvider:
    """
    Инициализирует и регистрирует глобальный провайдер трассировки OpenTelemetry.

    Связывает спаны текущего сервиса с именем микросервиса и окружением,
    настраивает пакетную отправку (BatchSpanProcessor) в консоль или в OTLP-коллектор.

    Returns: Настроенный экземпляр TracerProvider.
    """

    resource = Resource.create(
        {
            "service.name": observability_config.service_name,
            "deployment.environment.name": logging_config.environment,
        }
    )
    provider = TracerProvider(resource=resource)

    exporter: SpanExporter
    if observability_config.console_export:
        exporter = ConsoleSpanExporter()
    else:
        exporter = OTLPSpanExporter(
            endpoint=observability_config.otlp_endpoint,
            insecure=True,
        )

    provider.add_span_processor(BatchSpanProcessor(exporter))

    trace.set_tracer_provider(provider)

    return provider
