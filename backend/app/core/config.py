"""
Central application configuration.

All values are read from environment variables (see ../.env.example).
Uses pydantic-settings so misconfigured/missing values fail fast and loudly
instead of causing confusing runtime errors later.
"""
from functools import lru_cache
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    APP_NAME: str = "CSVTU Buddy"
    ENV: str = "development"

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./csvtu_buddy.db"

    # --- Auth ---
    JWT_SECRET_KEY: str = "change-this-to-a-long-random-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # --- CORS ---
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Optional AI Coach LLM hook ---
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # --- Optional GitHub Project Analyzer ---
    # Public repos work without this; setting it raises the GitHub API rate
    # limit from 60/hr (unauthenticated) to 5000/hr per the GitHub REST API
    # docs. Never sent to the frontend — used server-side only.
    GITHUB_TOKEN: str = ""

    # --- Seeding ---
    SEED_DEMO_DATA: bool = True

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.ENV.lower() in {"production", "prod"}:
            if self.JWT_SECRET_KEY == "change-this-to-a-long-random-secret-in-production":
                raise ValueError(
                    "JWT_SECRET_KEY must be replaced with a strong random secret in production."
                )
            if not self.CORS_ORIGINS.strip():
                raise ValueError("CORS_ORIGINS must be configured in production.")
        return self

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
