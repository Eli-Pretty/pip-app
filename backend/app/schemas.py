"""Request and response shapes (Pydantic models).

These are the public contract of the API. They are separate from the
database models so the API can stay stable when tables change, and so
internal fields (like Clerk ids) are never leaked by accident.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app import game_rules
from app.models import OccurrenceStatus, RecurrenceType, TaskStatus
from app.services import State


class TaskCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    recurrence_type: RecurrenceType
    days_of_week: list[int] | None = None  # only for specific_days; Mon=0
    start_date: date | None = None  # defaults to today
    end_date: date | None = None


class TaskEditIn(BaseModel):
    # Only "following" is supported for now: the change applies from
    # from_date (default today) onward. Editing a single occurrence is not
    # built yet, so any other value is rejected with a clear 422.
    scope: Literal["following"]
    title: str | None = Field(default=None, min_length=1, max_length=200)
    recurrence_type: RecurrenceType | None = None
    days_of_week: list[int] | None = None
    from_date: date | None = None


class TimezoneIn(BaseModel):
    timezone: str = Field(min_length=1, max_length=64)


class MeOut(BaseModel):
    timezone: str


class OccurrenceOut(BaseModel):
    id: int
    task_id: int
    title: str
    due_date: date
    status: OccurrenceStatus


class TaskOut(BaseModel):
    id: int
    title: str
    recurrence_type: RecurrenceType
    days_of_week: list[int] | None
    start_date: date
    end_date: date | None
    status: TaskStatus
    missed_streak: int


class PetOut(BaseModel):
    name: str
    species: str
    health: int
    max_health: int
    in_peril: bool  # health at or below the level where heals are buffed
    surplus_points: int
    upgrades: list[str]


class StateOut(BaseModel):
    today: date
    pet: PetOut
    completions_today: int
    rewarded_completions_remaining: int
    occurrences: list[OccurrenceOut]
    paused_tasks: list[TaskOut]


def pet_out(pet) -> PetOut:
    return PetOut(
        name=pet.name,
        species=pet.species,
        health=pet.health,
        max_health=game_rules.MAX_HEALTH,
        in_peril=pet.health <= game_rules.BUFF_THRESHOLD,
        surplus_points=pet.surplus_points,
        upgrades=sorted(upgrade.upgrade_key for upgrade in pet.upgrades),
    )


def task_out(task) -> TaskOut:
    return TaskOut(
        id=task.id,
        title=task.title,
        recurrence_type=task.recurrence_type,
        days_of_week=task.days_of_week,
        start_date=task.start_date,
        end_date=task.end_date,
        status=task.status,
        missed_streak=task.missed_streak,
    )


def state_out(state: State) -> StateOut:
    user = state.user
    remaining = max(0, game_rules.MAX_REWARDED_PER_DAY - user.completions_today)
    return StateOut(
        today=state.today,
        pet=pet_out(user.pet),
        completions_today=user.completions_today,
        rewarded_completions_remaining=remaining,
        occurrences=[
            OccurrenceOut(
                id=o.id,
                task_id=o.task_id,
                title=o.task.title,
                due_date=o.due_date,
                status=o.status,
            )
            for o in state.occurrences
        ],
        paused_tasks=[task_out(t) for t in state.paused_tasks],
    )
