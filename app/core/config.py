"""Typed settings loaded from environment variables and an optional .env file."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Urban Tandoor Platform"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000,http://localhost:8501"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "urban_tandoor"
    mongodb_server_selection_timeout_ms: int = Field(default=5000, ge=1000, le=30000)

    google_api_key: str = ""
    google_chat_model: str = "gemini-2.5-flash"
    google_embedding_model: str = "gemini-embedding-001"
    knowledge_upload_token: str = ""

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
