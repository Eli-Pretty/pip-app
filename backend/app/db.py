"""Database engine and session setup."""

import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Read from the environment so secrets never live in code.
# The default matches docker-compose.yml for local development.
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://pip:pip@localhost:5432/pip"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""
    with SessionLocal() as session:
        yield session
