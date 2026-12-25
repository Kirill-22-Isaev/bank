from pathlib import Path

from pydantic import (
    BaseModel,
    PostgresDsn,
)
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

BASE_DIR = Path(__file__).resolve().parents[2]


class LoggingConfig(BaseModel):
    level: str
    environment: str


class ObservabilityConfig(BaseModel):
    service_name: str
    otlp_endpoint: str
    console_export: bool = False


class KafkaConfig(BaseModel):
    bootstrap_servers: str
    transaction_topic: str
    transaction_group_id: str


class DataBaseConfig(BaseModel):
    url: PostgresDsn


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[
            BASE_DIR / ".env",
        ],
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
        extra="ignore",
    )
    db: DataBaseConfig
    observability: ObservabilityConfig
    kafka: KafkaConfig
    logging: LoggingConfig


settings = Settings()  # type: ignore[call-arg]
