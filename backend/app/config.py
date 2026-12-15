"""Typed, validated settings.

Values come from environment variables. For local development they can also
come from a .env file at the repo root (next to docker-compose.yml). Real
environment variables always win over the file, so in production (where the
platform injects variables and there is no .env) nothing changes.

pydantic-settings validates everything when the settings are first created, so
a malformed value fails at startup with a clear message instead of deep inside
a request.
"""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        # .env also holds POSTGRES_* values that only docker compose reads.
        extra="ignore",
    )

    # The default matches docker-compose.yml for local development.
    database_url: str = "postgresql+psycopg://pip:pip@localhost:5432/pip"

    # Where Clerk publishes the public keys that sign session tokens:
    # https://<your-clerk-frontend-api>/.well-known/jwks.json
    clerk_jwks_url: str | None = None
    # Optional: the token issuer (your Clerk Frontend API URL).
    clerk_issuer: str | None = None
    # Origins allowed to obtain tokens for this API (the token's "azp" claim),
    # for example https://app.example.com. Comma-separated in the environment.
    clerk_authorized_parties: Annotated[list[str], NoDecode] = []
    # Browser origins allowed to call this API (CORS). Comma-separated.
    allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    @field_validator("database_url", mode="after")
    @classmethod
    def _use_psycopg_driver(cls, value: str) -> str:
        # Managed hosts (Render, Heroku, ...) inject a "postgres://" or
        # "postgresql://" URL, which SQLAlchemy maps to the psycopg2 driver.
        # This project uses psycopg 3, so pin that driver explicitly.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @field_validator("clerk_jwks_url", "clerk_issuer", mode="before")
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        # An empty "CLERK_JWKS_URL=" line should mean "not configured".
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("clerk_authorized_parties", "allowed_origins", mode="before")
    @classmethod
    def _split_commas(cls, value: object) -> object:
        # NoDecode stops pydantic-settings from expecting JSON for lists, so
        # "a,b" works as written in .env.
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
