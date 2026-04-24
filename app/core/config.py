from __future__ import annotations

from app.domain.enums import LeadSource
from pydantic import Field, SecretStr, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
        validate_default=True,
    )

    app_name: str = "PipelineIQ"
    app_env: str = "local"
    debug: bool = False
    log_level: str = "INFO"
    uvicorn_reload: bool = False
    slack_notifications_enabled: bool = False
    slack_webhook_url: SecretStr | None = Field(default=None, repr=False)
    lead_action_queue_name: str = "lead_actions"
    lead_action_processing_queue_name: str = "lead_actions_processing"
    lead_action_max_retries: int = 3
    gmail_ingestion_enabled: bool = False
    gmail_poll_interval_seconds: int = 60
    gmail_imap_host: str = "imap.gmail.com"
    gmail_imap_port: int = 993
    gmail_imap_username: str | None = None
    gmail_imap_password: SecretStr | None = Field(default=None, repr=False)
    gmail_processed_message_ids_key: str = "gmail_processed_message_ids"
    internal_api_base_url: str = "http://localhost:8000"
    internal_api_timeout_seconds: float = 10.0
    gmail_lead_source: LeadSource = LeadSource.IMPORT

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "pipelineiq"
    postgres_user: str = "pipelineiq"
    postgres_password: SecretStr = Field(default=SecretStr("pipelineiq"), repr=False)
    database_url_override: str | None = Field(default=None, validation_alias="DATABASE_URL", repr=False)

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_url_override: str | None = Field(default=None, validation_alias="REDIS_URL", repr=False)

    @field_validator("slack_webhook_url", mode="before")
    @classmethod
    def normalize_slack_webhook_url(cls, value: str | SecretStr | None) -> str | SecretStr | None:
        if value is None:
            return None

        if isinstance(value, SecretStr):
            return value if value.get_secret_value().strip() else None

        return value if value.strip() else None

    @field_validator("gmail_imap_username", mode="before")
    @classmethod
    def normalize_gmail_imap_username(cls, value: str | None) -> str | None:
        if value is None:
            return None

        return value.strip() or None

    @field_validator("gmail_imap_password", mode="before")
    @classmethod
    def normalize_gmail_imap_password(cls, value: str | SecretStr | None) -> str | SecretStr | None:
        if value is None:
            return None

        if isinstance(value, SecretStr):
            return value if value.get_secret_value().strip() else None

        return value if value.strip() else None

    @computed_field(return_type=str)
    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override

        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        ).render_as_string(hide_password=False)

    @computed_field(return_type=str)
    @property
    def redis_url(self) -> str:
        if self.redis_url_override:
            return self.redis_url_override

        return (
            f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"
        )


settings = Settings()
