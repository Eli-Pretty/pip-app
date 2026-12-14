"""HTTP endpoints. Thin on purpose: validate, call a service, commit.

Every endpoint that changes data returns the full, refreshed state so the
frontend can redraw from a single response.
"""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app import services
from app.auth import get_current_user
from app.db import get_session
from app.models import User
from app.schemas import (
    MeOut,
    PetOut,
    StateOut,
    TaskCreateIn,
    TaskEditIn,
    TaskOut,
    TimezoneIn,
    pet_out,
    state_out,
    task_out,
)

router = APIRouter(prefix="/api")


def get_now() -> datetime | None:
    """The current time. None means "use the real clock".

    Tests override this dependency to control time.
    """
    return None


def _commit_and_respond(session: Session, user: User, now: datetime | None) -> StateOut:
    # get_state refreshes first, so what we return is always up to date.
    response = state_out(services.get_state(session, user, now))
    session.commit()
    return response


@router.get("/me", response_model=MeOut)
def read_me(user: User = Depends(get_current_user)):
    return MeOut(timezone=user.timezone)


@router.patch("/me", response_model=MeOut)
def update_me(
    body: TimezoneIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    services.update_timezone(session, user, body.timezone)
    session.commit()
    return MeOut(timezone=user.timezone)


@router.post("/refresh", response_model=StateOut)
def refresh(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    """Apply any missed-task damage and return the full state.

    A POST because it changes data. Safe to call repeatedly: calling it ten
    times has the same effect as calling it once.
    """
    return _commit_and_respond(session, user, now)


@router.get("/pet", response_model=PetOut)
def read_pet(user: User = Depends(get_current_user)):
    return pet_out(user.pet)


@router.get("/tasks", response_model=list[TaskOut])
def read_tasks(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    return [task_out(t) for t in services.list_tasks(session, user, now)]


@router.post("/tasks", response_model=StateOut, status_code=status.HTTP_201_CREATED)
def create_task(
    body: TaskCreateIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    services.refresh(session, user, now)
    services.create_task(
        session,
        user,
        body.title,
        body.recurrence_type,
        start_date=body.start_date,
        days_of_week=body.days_of_week,
        end_date=body.end_date,
        now=now,
    )
    return _commit_and_respond(session, user, now)


@router.patch("/tasks/{task_id}", response_model=StateOut)
def edit_task(
    task_id: int,
    body: TaskEditIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    services.refresh(session, user, now)
    services.edit_task_following(
        session,
        user,
        task_id,
        title=body.title,
        recurrence_type=body.recurrence_type,
        days_of_week=body.days_of_week,
        from_date=body.from_date,
        now=now,
    )
    return _commit_and_respond(session, user, now)


@router.delete("/tasks/{task_id}", response_model=StateOut)
def delete_task(
    task_id: int,
    scope: Literal["this", "following"] = Query(...),
    occurrence_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    services.refresh(session, user, now)
    services.delete_task(session, user, task_id, scope, occurrence_id, now)
    return _commit_and_respond(session, user, now)


@router.post("/tasks/{task_id}/resume", response_model=StateOut)
def resume_task(
    task_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    services.refresh(session, user, now)
    services.resume_task(session, user, task_id, now)
    return _commit_and_respond(session, user, now)


@router.post("/occurrences/{occurrence_id}/complete", response_model=StateOut)
def complete_occurrence(
    occurrence_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    services.complete_occurrence(session, user, occurrence_id, now)
    return _commit_and_respond(session, user, now)


@router.post("/upgrades/{upgrade_key}/purchase", response_model=StateOut)
def purchase_upgrade(
    upgrade_key: str,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    now: datetime | None = Depends(get_now),
):
    services.refresh(session, user, now)
    services.purchase_upgrade(session, user, upgrade_key)
    return _commit_and_respond(session, user, now)


@router.get("/health", include_in_schema=False)
def api_health(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {"status": "ok"}
