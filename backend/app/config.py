"""Settings read from environment variables (never hard-coded)."""

import os
from dataclasses import dataclass
from functools import lru_cache


def _split(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(",") if part.strip())


@dataclass(frozen=True)
class Settings:
    # Where Clerk publishes the public keys that sign session tokens:
    # https://<your-clerk-frontend-api>/.well-known/jwks.json
    clerk_jwks_url: str | None
    # Optional: the token issuer (your Clerk Frontend API URL).
    clerk_issuer: str | None
    # Origins allowed to obtain tokens for this API (the token's "azp" claim),
    # for example https://app.example.com. Comma-separated in the environment.
    clerk_authorized_parties: tuple[str, ...]
    # Browser origins allowed to call this API (CORS).
    allowed_origins: tuple[str, ...]


@lru_cache
def get_settings() -> Settings:
    return Settings(
        clerk_jwks_url=os.environ.get("CLERK_JWKS_URL"),
        clerk_issuer=os.environ.get("CLERK_ISSUER"),
        clerk_authorized_parties=_split(os.environ.get("CLERK_AUTHORIZED_PARTIES", "")),
        allowed_origins=_split(
            os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000")
        ),
    )
