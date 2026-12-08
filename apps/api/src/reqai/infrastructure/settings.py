from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

API_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=API_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://reqai:local-dev-only@localhost:5432/reqai"
    cors_origins: str = "http://localhost:3000"
    supabase_jwt_issuer: str | None = None
    supabase_jwks_url: str | None = None
    supabase_jwt_audience: str = "authenticated"
    supabase_jwt_algorithms: str = "ES256,RS256,HS256"
    supabase_jwt_secret: SecretStr | None = None
    llm_mode: Literal["fake", "gemini"] = "fake"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    max_calls_per_day: int = 12
    max_output_tokens: int = 2000
    analysis_timeout_seconds: int = 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_jwt_algorithms(self) -> list[str]:
        return [
            algorithm.strip()
            for algorithm in self.supabase_jwt_algorithms.split(",")
            if algorithm.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()

