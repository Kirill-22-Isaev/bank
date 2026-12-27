import logging
import sys
from typing import Any

from core.config import (
    LoggingConfig,
    ObservabilityConfig,
)
from core.logging.formatter import JSONFormatter


class BankStreamHandler(logging.StreamHandler[Any]):
    pass


def setup_logging(
        logging_config: LoggingConfig,
        observability_config: ObservabilityConfig,
) -> None:
    """
    Настраивает корневой логгер для вывода структурированных JSON-логов в stdout.

    Логи пишутся в стандартный поток вывода контейнера для последующего сбора
    внешним агентом (Vector / Fluent Bit / OTel Collector). Повторный вызов безопасен:
    обновляет уровень и форматтер у существующего хэндлера без дублирования.

    Args:
    service_name: Имя микросервиса, добавляемое в каждую JSON-запись.
    log_level: Уровень логирования. Если не передан, берется из настроек приложения.
    """

    logger = logging.getLogger()
    logger.setLevel(logging_config.level.upper())

    for handler in logger.handlers:
        if isinstance(handler, BankStreamHandler):
            handler.setLevel(logging_config.level)
            handler.setFormatter(
                JSONFormatter(
                    service_name=observability_config.service_name,
                    environment=logging_config.environment,
                )
            )
            return

    handler = BankStreamHandler(stream=sys.stdout)
    handler.setLevel(logging_config.level)
    handler.setFormatter(
        JSONFormatter(
            service_name=observability_config.service_name,
            environment=logging_config.environment,
        )
    )

    logger.addHandler(handler)

