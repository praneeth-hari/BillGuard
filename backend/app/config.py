"""Application configuration loaded from environment variables."""

import json
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the BillGuard backend."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg://billguard:billguard@localhost:5432/billguard"
    REFERENCE_DATABASE_URL: str | None = None
    REDIS_URL: str = "redis://localhost:6379/0"
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b-instruct"
    OLLAMA_TIMEOUT_SECONDS: float = 15.0
    UPLOAD_DIR: str = "uploads"
    RATE_LIMIT_PER_MINUTE: int = 10
    TASK_RUNNER: Literal["celery", "inline"] = "celery"
    CELERY_TASK_ALWAYS_EAGER: bool = False
    TRUST_PROXY: bool = False
    ENABLE_LLM_FALLBACK: bool = False
    ENABLE_COMPLAINT_LLM_POLISH: bool = False
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                return [str(v).strip() for v in parsed if str(v).strip()]
            return [part.strip() for part in stripped.split(",") if part.strip()]
        return ["http://localhost:5173"]


settings = Settings()
