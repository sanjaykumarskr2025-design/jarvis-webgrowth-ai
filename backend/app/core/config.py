"""Centralized environment-based configuration for JARVIS WebGrowth AI."""
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "JARVIS WebGrowth AI — Personal Edition"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    ALLOW_PUBLIC_REGISTRATION: bool = False  # Personal owner-controlled mode (first user bootstrap always allowed)

    DATABASE_URL: str = "sqlite:///./jarvis_webgrowth.db"
    REDIS_URL: str = ""

    # In production JWT_SECRET_KEY MUST be supplied via environment variable.
    JWT_SECRET_KEY: str = "dev-only-insecure-change-me-in-production-0123456789abcdef"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RESET_TOKEN_EXPIRE_MINUTES: int = 30

    CORS_ORIGINS: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "https://sanjaykumarskr2025-design.github.io"
    )

    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    AUTOMATION_MAX_CONCURRENT_SESSIONS: int = 3
    AUTOMATION_TIMEOUT_SECONDS: int = 30
    AUTOMATION_MAX_REDIRECTS: int = 5
    AUTOMATION_ALLOW_LOCALHOST_FOR_DEV: bool = False
    SIMULATION_MAX_SESSIONS: int = 50
    SIMULATION_MAX_CONCURRENT: int = 5
    SIMULATION_MAX_RPS: int = 10
    AUTOMATION_USER_AGENT: str = (
        "JARVIS-WebGrowth-TestBot/2.0 (+personal-authorized-testing; not-human-traffic)"
    )

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_TIMEOUT_SECONDS: int = 30

    CLOUD_AI_BASE_URL: str = ""
    CLOUD_AI_API_KEY: str = ""
    CLOUD_AI_MODEL: str = ""

    SCREENSHOTS_DIR: str = "./screenshots"

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_env(cls, value: str) -> str:
        allowed = {"development", "staging", "production", "test"}
        v = value.lower().strip()
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {sorted(allowed)}")
        return v

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and (
        "dev-only-insecure" in settings.JWT_SECRET_KEY
        or "CHANGE_ME" in settings.JWT_SECRET_KEY
        or len(settings.JWT_SECRET_KEY) < 32
    ):
        raise RuntimeError(
            "Production startup blocked: JWT_SECRET_KEY must be set to a strong "
            "random secret (at least 32 characters)."
        )
    return settings
