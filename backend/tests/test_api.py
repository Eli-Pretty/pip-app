from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import AuthError, get_verifier
from app.db import get_session
from app.main import app
from app.models import Base, Pet, User
from app.routes import get_now

# 15:00 UTC on Dec 14 is 08:00 on Dec 14 in Edmonton.
NOW = datetime(2026, 12, 14, 15, 0, tzinfo=UTC)


class FakeVerifier:
    """Accepts tokens shaped like 'token-<clerk id>'."""

    def verify(self, token):
        if not token.startswith("token-"):
            raise AuthError("bad token")
        return {"sub": token.removeprefix("token-")}


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared in-memory database for all threads
    )
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def clock():
    """A mutable clock so a test can move time forward."""
    return {"now": NOW}


@pytest.fixture
def client(engine, clock):
    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_verifier] = lambda: FakeVerifier()
    app.dependency_overrides[get_now] = lambda: clock["now"]
    yield TestClient(app)
    app.dependency_overrides.clear()


def as_user(name="alice"):
    return {"Authorization": f"Bearer token-{name}"}


def create_daily(client, title="Walk", user="alice", **extra):
    body = {"title": title, "recurrence_type": "daily", **extra}
    return client.post("/api/tasks", json=body, headers=as_user(user))


def set_pet(engine, clerk_id="alice", **fields):
    with Session(engine) as session:
        pet = session.scalar(
            select(Pet).join(User).where(User.clerk_user_id == clerk_id)
        )
        for name, value in fields.items():
            setattr(pet, name, value)
        session.commit()


def only(occurrences, **match):
    found = [o for o in occurrences if all(o[k] == v for k, v in match.items())]
    assert len(found) == 1, found
    return found[0]


# --- authentication ---


def test_requests_without_a_token_are_rejected(client):
    assert client.get("/api/pet").status_code == 401


def test_requests_with_a_bad_token_are_rejected(client):
    response = client.get("/api/pet", headers={"Authorization": "Bearer nope"})
    assert response.status_code == 401


def test_first_request_creates_the_user_and_a_full_health_pet(client):
    response = client.get("/api/pet", headers=as_user())
    assert response.status_code == 200
    pet = response.json()
    assert pet["health"] == pet["max_health"] == 250
    assert pet["species"] == "corgi"
    assert pet["in_peril"] is False
    assert pet["upgrades"] == []


def test_users_are_isolated(client):
    create_daily(client, user="alice")
    assert client.get("/api/tasks", headers=as_user("bob")).json() == []


# --- account ---


def test_timezone_can_be_read_and_changed(client):
    assert client.get("/api/me", headers=as_user()).json() == {
        "timezone": "America/Edmonton"
    }
    response = client.patch(
        "/api/me", json={"timezone": "America/Toronto"}, headers=as_user()
    )
    assert response.json() == {"timezone": "America/Toronto"}


def test_invalid_timezone_is_rejected(client):
    response = client.patch(
        "/api/me", json={"timezone": "Mars/Olympus"}, headers=as_user()
    )
    assert response.status_code == 422


# --- creating tasks ---


def test_creating_a_task_returns_state_with_todays_occurrence(client):
    response = create_daily(client, "  Walk  ")
    assert response.status_code == 201
    state = response.json()
    assert state["today"] == "2026-12-14"
    occurrence = only(state["occurrences"], due_date="2026-12-14")
    assert occurrence["title"] == "Walk"
    assert occurrence["status"] == "pending"


def test_invalid_tasks_are_rejected(client):
    headers = as_user()
    empty = client.post(
        "/api/tasks", json={"title": "", "recurrence_type": "daily"}, headers=headers
    )
    past = create_daily(client, start_date="2026-12-13")
    no_days = client.post(
        "/api/tasks",
        json={"title": "Gym", "recurrence_type": "specific_days"},
        headers=headers,
    )
    unknown = client.post(
        "/api/tasks", json={"title": "x", "recurrence_type": "hourly"}, headers=headers
    )
    assert [r.status_code for r in (empty, past, no_days, unknown)] == [422] * 4


def test_task_list_shows_running_tasks(client):
    create_daily(client, "Walk")
    tasks = client.get("/api/tasks", headers=as_user()).json()
    assert [(t["title"], t["status"]) for t in tasks] == [("Walk", "active")]


# --- completing ---


def test_completing_heals_updates_counters_and_marks_done(client):
    state = create_daily(client).json()
    occurrence_id = state["occurrences"][0]["id"]

    response = client.post(
        f"/api/occurrences/{occurrence_id}/complete", headers=as_user()
    )

    assert response.status_code == 200
    state = response.json()
    assert state["pet"]["health"] == 250
    assert state["pet"]["surplus_points"] == 5  # full health: overflow becomes surplus
    assert state["completions_today"] == 1
    assert state["rewarded_completions_remaining"] == 6
    assert only(state["occurrences"], id=occurrence_id)["status"] == "done"


def test_completing_twice_is_a_conflict(client):
    occurrence_id = create_daily(client).json()["occurrences"][0]["id"]
    path = f"/api/occurrences/{occurrence_id}/complete"
    client.post(path, headers=as_user())
    assert client.post(path, headers=as_user()).status_code == 409


def test_cannot_complete_someone_elses_occurrence(client):
    occurrence_id = create_daily(client, user="alice").json()["occurrences"][0]["id"]
    response = client.post(
        f"/api/occurrences/{occurrence_id}/complete", headers=as_user("bob")
    )
    assert response.status_code == 404


# --- missing tasks over time ---


def advance_to_dec_17(client, clock):
    create_daily(client)
    clock["now"] = NOW + timedelta(days=3)
    return client.post("/api/refresh", headers=as_user()).json()


def test_refresh_applies_damage_once_and_pauses_the_task(client, clock):
    state = advance_to_dec_17(client, clock)

    assert state["pet"]["health"] == 250 - 75
    assert len(state["paused_tasks"]) == 1
    statuses = {o["due_date"]: o["status"] for o in state["occurrences"]}
    assert statuses == {
        "2026-12-14": "missed",
        "2026-12-15": "missed",
        "2026-12-16": "missed",
        "2026-12-17": "pending",
    }

    again = client.post("/api/refresh", headers=as_user()).json()
    assert again["pet"]["health"] == 175  # repeating a refresh changes nothing


def test_completing_a_missed_occurrence_is_done_late_with_no_effects(client, clock):
    state = advance_to_dec_17(client, clock)
    missed = only(state["occurrences"], due_date="2026-12-14")

    state = client.post(
        f"/api/occurrences/{missed['id']}/complete", headers=as_user()
    ).json()

    assert only(state["occurrences"], id=missed["id"])["status"] == "done_late"
    assert state["pet"]["health"] == 175
    assert state["pet"]["surplus_points"] == 0
    assert state["completions_today"] == 0


def test_resuming_a_paused_task_clears_the_prompt_without_cost(client, clock):
    state = advance_to_dec_17(client, clock)
    task_id = state["paused_tasks"][0]["id"]

    state = client.post(f"/api/tasks/{task_id}/resume", headers=as_user()).json()

    assert state["paused_tasks"] == []
    assert state["pet"]["health"] == 175


# --- upgrades ---


def test_buying_an_upgrade_spends_surplus(client, engine):
    client.get("/api/pet", headers=as_user())
    set_pet(engine, surplus_points=35)

    response = client.post("/api/upgrades/large_field/purchase", headers=as_user())

    pet = response.json()["pet"]
    assert pet["upgrades"] == ["large_field"]
    assert pet["surplus_points"] == 5


def test_upgrade_errors(client, engine):
    client.get("/api/pet", headers=as_user())
    set_pet(engine, surplus_points=35)
    client.post("/api/upgrades/large_field/purchase", headers=as_user())

    owned = client.post("/api/upgrades/large_field/purchase", headers=as_user())
    poor = client.post("/api/upgrades/chew_toy/purchase", headers=as_user())
    unknown = client.post("/api/upgrades/jetpack/purchase", headers=as_user())

    assert (owned.status_code, poor.status_code, unknown.status_code) == (409, 409, 422)


# --- deleting ---


def test_delete_this_removes_only_that_occurrence(client):
    state = create_daily(client).json()
    task_id = state["occurrences"][0]["task_id"]
    occurrence_id = state["occurrences"][0]["id"]

    response = client.delete(
        f"/api/tasks/{task_id}?scope=this&occurrence_id={occurrence_id}",
        headers=as_user(),
    )

    assert response.json()["occurrences"] == []
    assert len(client.get("/api/tasks", headers=as_user()).json()) == 1  # still running


def test_delete_following_removes_the_series(client):
    task_id = create_daily(client).json()["occurrences"][0]["task_id"]

    response = client.delete(f"/api/tasks/{task_id}?scope=following", headers=as_user())

    assert response.status_code == 200
    assert response.json()["occurrences"] == []
    assert client.get("/api/tasks", headers=as_user()).json() == []


def test_delete_requires_a_valid_scope(client):
    task_id = create_daily(client).json()["occurrences"][0]["task_id"]
    path = f"/api/tasks/{task_id}"
    assert client.delete(path, headers=as_user()).status_code == 422
    assert client.delete(path + "?scope=all", headers=as_user()).status_code == 422
    assert client.delete(path + "?scope=this", headers=as_user()).status_code == 422


def test_deleting_keeps_history_and_damage(client, clock):
    state = advance_to_dec_17(client, clock)
    task_id = state["paused_tasks"][0]["id"]

    state = client.delete(
        f"/api/tasks/{task_id}?scope=following", headers=as_user()
    ).json()

    assert state["pet"]["health"] == 175  # no refund
    assert only(state["occurrences"], due_date="2026-12-14")["status"] == "missed"


def test_cannot_delete_someone_elses_task(client):
    task_id = create_daily(client, user="alice").json()["occurrences"][0]["task_id"]
    response = client.delete(
        f"/api/tasks/{task_id}?scope=following", headers=as_user("bob")
    )
    assert response.status_code == 404


# --- editing ---


def test_edit_following_renames_from_today(client):
    task_id = create_daily(client, "Walk").json()["occurrences"][0]["task_id"]

    response = client.patch(
        f"/api/tasks/{task_id}",
        json={"scope": "following", "title": "Long walk"},
        headers=as_user(),
    )

    state = response.json()
    assert [o["title"] for o in state["occurrences"]] == ["Long walk"]
    tasks = client.get("/api/tasks", headers=as_user()).json()
    assert [t["title"] for t in tasks] == ["Long walk"]


def test_edit_after_completing_today_starts_tomorrow(client):
    state = create_daily(client, "Walk").json()
    task_id = state["occurrences"][0]["task_id"]
    occurrence_id = state["occurrences"][0]["id"]
    client.post(f"/api/occurrences/{occurrence_id}/complete", headers=as_user())

    response = client.patch(
        f"/api/tasks/{task_id}",
        json={"scope": "following", "title": "Long walk"},
        headers=as_user(),
    )

    state = response.json()
    # Today's finished occurrence keeps its original title and result.
    assert only(state["occurrences"], id=occurrence_id)["title"] == "Walk"
    assert only(state["occurrences"], id=occurrence_id)["status"] == "done"
    new_task = [
        t
        for t in client.get("/api/tasks", headers=as_user()).json()
        if t["title"] == "Long walk"
    ]
    assert [t["start_date"] for t in new_task] == ["2026-12-15"]


def test_edit_scope_this_is_not_supported_yet(client):
    task_id = create_daily(client).json()["occurrences"][0]["task_id"]
    response = client.patch(
        f"/api/tasks/{task_id}", json={"scope": "this", "title": "x"}, headers=as_user()
    )
    assert response.status_code == 422


def test_edit_carries_over_the_missed_streak(client, clock):
    state = advance_to_dec_17(client, clock)
    task_id = state["paused_tasks"][0]["id"]

    state = client.patch(
        f"/api/tasks/{task_id}",
        json={"scope": "following", "title": "Walk the corgi"},
        headers=as_user(),
    ).json()

    paused = state["paused_tasks"]
    assert [(t["title"], t["missed_streak"]) for t in paused] == [("Walk the corgi", 3)]
