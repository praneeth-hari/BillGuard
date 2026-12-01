"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the BillGuard backend."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg://billguard:billguard@localhost:5432/billguard"
    REDIS_URL: str = "redis://localhost:6379/0"
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b-instruct"
    OLLAMA_TIMEOUT_SECONDS: float = 15.0
    UPLOAD_DIR: str = "uploads"
    RATE_LIMIT_PER_MINUTE: int = 10
    CELERY_TASK_ALWAYS_EAGER: bool = False
    ENABLE_COMPLAINT_LLM_POLISH: bool = False
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]


settings = Settings()
