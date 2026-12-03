from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LLMTrace"
    environment: str = "development"
    database_url: str = Field(
        default="postgresql+psycopg://llmtrace:llmtrace_dev@127.0.0.1:5433/llmtrace"
    )
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    max_request_body_bytes: int = 2_000_000
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.5-flash"


@lru_cache
def get_settings() -> Settings:
    return Settings()
