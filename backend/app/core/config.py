import json
import os
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env lives at the repository root (one level above backend/)
_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


def _normalize_async_pg_url(url: str) -> str:
    """Convert standard postgres:// or postgresql:// URLs (e.g. Render) to asyncpg."""
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url[len("postgresql://") :]
    return url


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

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, v: object) -> object:
        if isinstance(v, str):
            raw = v.strip()
            if not raw:
                return []
            if raw.startswith("["):
                return json.loads(raw)
            return [origin.strip() for origin in raw.split(",") if origin.strip()]
        return v

    @field_validator("db_connection_string", mode="before")
    @classmethod
    def _normalize_db_url(cls, v: object) -> object:
        if isinstance(v, str) and v.strip():
            return _normalize_async_pg_url(v.strip())
        return v

    def model_post_init(self, __context: object) -> None:
        # Support Render's default DATABASE_URL env var when DB_CONNECTION_STRING is unset
        if "DB_CONNECTION_STRING" not in os.environ and os.environ.get("DATABASE_URL"):
            self.db_connection_string = _normalize_async_pg_url(
                os.environ["DATABASE_URL"].strip()
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
