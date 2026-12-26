from pathlib import Path

from pydantic import (
    BaseModel,
    PostgresDsn,
)
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

BASE_DIR = Path(__file__).resolve().parents[1]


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
    host: str
    port: int = 5432
    database: str
    user: str
    password: str
    echo: bool = False
    echo_pool: bool = False
    pool_size: int = 5
    max_overflow: int = 10

    @property
    def url(self) -> PostgresDsn:
        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            host=self.host,
            port=self.port,
            username=self.user,
            password=self.password,
            path=self.database,
        )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=None,
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
        extra="ignore",
    )
    db: DataBaseConfig
    observability: ObservabilityConfig
    kafka: KafkaConfig
    logging: LoggingConfig


def get_settings(env_path: str | Path) -> Settings:
    class ServiceSettings(Settings):
        model_config = SettingsConfigDict(
            **Settings.model_config,
            env_file=env_path,
        )

    return ServiceSettings() # type: ignore[call-arg]


settings = Settings() # type: ignore[call-arg]
