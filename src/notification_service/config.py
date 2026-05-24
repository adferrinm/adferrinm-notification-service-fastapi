from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_host: str = "0.0.0.0"
    app_port: int = 5000

    provider_base_url: str = "http://localhost:3001"
    provider_api_key: str = "test-dev-2026"
    provider_timeout_seconds: float = 5.0

    worker_concurrency: int = Field(default=8, ge=1)
    retry_max_attempts: int = Field(default=3, ge=1)
    retry_initial_backoff_ms: int = Field(default=100, ge=10)

    log_level: str = "INFO"
    log_format: str = "json"
