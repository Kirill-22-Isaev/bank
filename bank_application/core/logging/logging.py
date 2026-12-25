import logging
import sys
from typing import Any

from core.config import settings
from core.logging.formatter import JSONFormatter


class BankStreamHandler(logging.StreamHandler[Any]):
    pass


def setup_logging(
    service_name: str,
    log_level: str | None = None,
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

    if log_level is None:
        log_level = settings.logging.level

    logger = logging.getLogger()
    logger.setLevel(log_level)

    for handler in logger.handlers:
        if isinstance(handler, BankStreamHandler):
            handler.setLevel(log_level)
            handler.setFormatter(
                JSONFormatter(
                    service_name=service_name,
                    environment=settings.logging.environment,
                )
            )
            return

    handler = BankStreamHandler(stream=sys.stdout)
    handler.setLevel(log_level)
    handler.setFormatter(
        JSONFormatter(
            service_name=service_name,
            environment=settings.logging.environment,
        )
    )

    logger.addHandler(handler)

