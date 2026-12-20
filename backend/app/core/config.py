from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env lives at the repository root (one level above backend/)
_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ROOT_ENV, extra="ignore")

    app_env: str = "dev"
    backend_cors_origins: list[str] = ["http://localhost:5173"]

    db_connection_string: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_tms"
    test_db_connection_string: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_tms_test"
    )

    secret_key: str = "dev-only-insecure-key-change-me"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    seed_admin_password: str = "Admin123!"

    # AI (Phase 3): "heuristic" (default, offline), "openai", or "nvidia"
    ai_provider: str = "heuristic"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    nvidia_api_key: str | None = None  # env: NVIDIA_API_KEY
    nvidia_model: str = "qwen/qwen4-35b-a3b"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
