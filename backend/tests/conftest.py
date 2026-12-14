import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base, Pet, User


@pytest.fixture
def session():
    """A fresh in-memory SQLite database for every test."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def make_user(session, clerk_id="user_1", timezone="America/Edmonton"):
    user = User(clerk_user_id=clerk_id, timezone=timezone)
    user.pet = Pet()
    session.add(user)
    session.flush()
    return user
