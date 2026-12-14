"""Application services: where game rules meet the database.

game_rules.py decides *what* should happen (pure functions).
This file decides *when* and saves the results. Each function takes an
open session and does NOT commit; the caller (the API layer) owns the
transaction, so a failure rolls everything back together.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import game_rules
from app.models import (
    OccurrenceStatus,
    Pet,
    PetUpgrade,
    RecurrenceType,
    Task,
    TaskOccurrence,
    TaskStatus,
    User,
)
from app.recurrence import occurrence_dates


class NotFoundError(LookupError):
    """The record does not exist, or it belongs to someone else."""


class AlreadyCompletedError(ValueError):
    pass


class InvalidTaskError(ValueError):
    pass


class UnknownUpgradeError(ValueError):
    pass


class AlreadyOwnedError(ValueError):
    pass


class InvalidTimezoneError(ValueError):
    pass


# How many days back the state payload shows (so a missed task can be
# marked "done late").
RECENT_DAYS = 6


def user_today(user: User, now: datetime | None = None) -> date:
    """The current date in the USER's time zone.

    `now` can be passed in so tests control the clock.
    """
    now = now or datetime.now(UTC)
    return now.astimezone(ZoneInfo(user.timezone)).date()


def _generate_occurrences(session: Session, task: Task, today: date) -> None:
    """Create the occurrences this task has not had generated yet."""
    wanted = occurrence_dates(
        task.recurrence_type,
        task.start_date,
        up_to=today,
        days_of_week=task.days_of_week,
        end_date=task.end_date,
        after=task.generated_through,
    )
    existing = set(
        session.scalars(
            select(TaskOccurrence.due_date).where(TaskOccurrence.task_id == task.id)
        )
    )
    for due in wanted:
        if due not in existing:
            session.add(TaskOccurrence(task_id=task.id, due_date=due))
    task.generated_through = today


def refresh(session: Session, user: User, now: datetime | None = None) -> None:
    """Bring the user's account up to date. Safe to call repeatedly.

    1. Reset the daily completion counter if the local day changed.
    2. Generate any occurrences that are now due (active tasks only).
    3. Every pending occurrence from before today becomes MISSED, and the
       miss rules are applied once, oldest first.

    An occurrence leaves PENDING exactly once, in the same transaction as
    its damage, so calling this ten times equals calling it once.
    """
    today = user_today(user, now)
    pet = user.pet

    if user.completions_date != today:
        user.completions_today = 0
        user.completions_date = today

    tasks = session.scalars(
        select(Task).where(Task.user_id == user.id, Task.deleted_at.is_(None))
    ).all()
    for task in tasks:
        if task.status is TaskStatus.ACTIVE:
            _generate_occurrences(session, task, today)
    session.flush()

    overdue = session.scalars(
        select(TaskOccurrence)
        .join(Task)
        .where(
            Task.user_id == user.id,
            Task.deleted_at.is_(None),
            TaskOccurrence.status == OccurrenceStatus.PENDING,
            TaskOccurrence.due_date < today,
        )
        .order_by(TaskOccurrence.due_date, TaskOccurrence.id)
    ).all()
    for occurrence in overdue:
        task = occurrence.task
        # apply_miss does nothing once a task is paused, so a long absence
        # costs at most MAX_MISS hits per task.
        pet.health, task.missed_streak, paused = game_rules.apply_miss(
            pet.health, task.missed_streak, task.status is TaskStatus.PAUSED
        )
        task.status = TaskStatus.PAUSED if paused else TaskStatus.ACTIVE
        occurrence.status = OccurrenceStatus.MISSED
    session.flush()


def _validate_recurrence(
    recurrence_type: RecurrenceType, days_of_week: list[int] | None
) -> list[int] | None:
    """Return days_of_week normalised: only SPECIFIC_DAYS keeps weekdays."""
    if recurrence_type is RecurrenceType.SPECIFIC_DAYS:
        if not days_of_week or any(d not in range(7) for d in days_of_week):
            raise InvalidTaskError("Pick at least one weekday (0=Mon ... 6=Sun)")
        return sorted(set(days_of_week))
    return None


def create_task(
    session: Session,
    user: User,
    title: str,
    recurrence_type: RecurrenceType,
    start_date: date | None = None,
    days_of_week: list[int] | None = None,
    end_date: date | None = None,
    now: datetime | None = None,
) -> Task:
    """Create a task. The first occurrence is due on its start date."""
    today = user_today(user, now)
    start_date = start_date or today

    title = title.strip()
    if not title:
        raise InvalidTaskError("A task needs a title")
    if start_date < today:
        raise InvalidTaskError("A task cannot start in the past")
    if end_date is not None and end_date < start_date:
        raise InvalidTaskError("end_date cannot be before start_date")
    days_of_week = _validate_recurrence(recurrence_type, days_of_week)
    if recurrence_type is RecurrenceType.ONCE:
        end_date = start_date  # a one-off task is over after its day

    task = Task(
        user_id=user.id,
        title=title,
        recurrence_type=recurrence_type,
        days_of_week=days_of_week,
        start_date=start_date,
        end_date=end_date,
    )
    session.add(task)
    session.flush()
    _generate_occurrences(session, task, today)
    session.flush()
    return task


def _get_owned_task(session: Session, user: User, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None or task.user_id != user.id or task.deleted_at is not None:
        raise NotFoundError("Task not found")
    return task


def _get_owned_occurrence(
    session: Session, user: User, occurrence_id: int
) -> TaskOccurrence:
    occurrence = session.get(TaskOccurrence, occurrence_id)
    if (
        occurrence is None
        or occurrence.task.user_id != user.id
        or occurrence.task.deleted_at is not None
    ):
        # Same error for "missing" and "not yours", so ids cannot be probed.
        raise NotFoundError("Occurrence not found")
    return occurrence


def complete_occurrence(
    session: Session,
    user: User,
    occurrence_id: int,
    now: datetime | None = None,
) -> TaskOccurrence:
    """Mark an occurrence complete.

    - Pending, on time: heal the pet, maybe earn surplus, reset the streak.
    - Already missed: becomes DONE_LATE with no game effects at all.
    """
    refresh(session, user, now)  # so a stale pending occurrence is judged fairly
    occurrence = _get_owned_occurrence(session, user, occurrence_id)
    task, pet = occurrence.task, user.pet
    stamp = now or datetime.now(UTC)

    if occurrence.status is OccurrenceStatus.MISSED:
        occurrence.status = OccurrenceStatus.DONE_LATE
        occurrence.completed_at = stamp
        return occurrence

    if occurrence.status is not OccurrenceStatus.PENDING:
        raise AlreadyCompletedError("Occurrence is already completed")

    pet.health, pet.surplus_points = game_rules.apply_completion(
        pet.health, pet.surplus_points, user.completions_today
    )
    user.completions_today += 1
    task.missed_streak, paused = game_rules.apply_task_completion(
        task.missed_streak, task.status is TaskStatus.PAUSED
    )
    task.status = TaskStatus.PAUSED if paused else TaskStatus.ACTIVE
    occurrence.status = OccurrenceStatus.DONE
    occurrence.completed_at = stamp
    return occurrence


def resume_task(
    session: Session, user: User, task_id: int, now: datetime | None = None
) -> Task:
    """Resume a paused task: clear its streak and start generating again.

    Time spent paused is not backfilled, so resuming never creates misses.
    """
    task = _get_owned_task(session, user, task_id)

    today = user_today(user, now)
    task.missed_streak, paused = game_rules.resume_task(
        task.missed_streak, task.status is TaskStatus.PAUSED
    )
    task.status = TaskStatus.PAUSED if paused else TaskStatus.ACTIVE
    task.generated_through = today - timedelta(days=1)
    _generate_occurrences(session, task, today)
    session.flush()
    return task


def purchase_upgrade(session: Session, user: User, upgrade_key: str) -> PetUpgrade:
    """Spend surplus points on an upgrade the pet does not own yet."""
    if upgrade_key not in game_rules.UPGRADE_KEYS:
        raise UnknownUpgradeError(f"Unknown upgrade: {upgrade_key}")
    pet = user.pet
    if any(owned.upgrade_key == upgrade_key for owned in pet.upgrades):
        raise AlreadyOwnedError("Upgrade already owned")

    # Raises InsufficientSurplusError if the balance is too low.
    pet.surplus_points = game_rules.purchase_upgrade(pet.surplus_points)
    upgrade = PetUpgrade(pet_id=pet.id, upgrade_key=upgrade_key)
    session.add(upgrade)
    session.flush()
    session.refresh(pet)
    return upgrade


# --- accounts ---


def get_or_create_user(session: Session, clerk_user_id: str) -> User:
    """Find the user for a verified Clerk id, creating user + pet on first visit.

    The row is locked (FOR UPDATE on Postgres) so two simultaneous requests
    from one user are processed one after the other.
    """
    query = select(User).where(User.clerk_user_id == clerk_user_id).with_for_update()
    user = session.scalar(query)
    if user is not None:
        return user

    user = User(clerk_user_id=clerk_user_id)
    user.pet = Pet()
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        # Another request created the same user a moment ago: use theirs.
        session.rollback()
        user = session.scalar(query)
    return user


def update_timezone(session: Session, user: User, timezone_name: str) -> User:
    try:
        ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise InvalidTimezoneError(f"Unknown time zone: {timezone_name}") from exc
    user.timezone = timezone_name
    session.flush()
    return user


# --- reading state ---


@dataclass
class State:
    today: date
    user: User
    occurrences: list[TaskOccurrence]  # the last RECENT_DAYS days plus today
    paused_tasks: list[Task]  # tasks waiting for a resume-or-remove decision


def get_state(session: Session, user: User, now: datetime | None = None) -> State:
    """Refresh the account, then return everything the home screen needs."""
    refresh(session, user, now)
    today = user_today(user, now)

    occurrences = session.scalars(
        select(TaskOccurrence)
        .join(Task)
        .where(
            Task.user_id == user.id,
            Task.deleted_at.is_(None),
            TaskOccurrence.due_date >= today - timedelta(days=RECENT_DAYS),
            TaskOccurrence.due_date <= today,
        )
        .order_by(TaskOccurrence.due_date.desc(), TaskOccurrence.id)
    ).all()
    paused = session.scalars(
        select(Task)
        .where(
            Task.user_id == user.id,
            Task.deleted_at.is_(None),
            Task.status == TaskStatus.PAUSED,
            # Only ask about tasks that would still run tomorrow. A series that
            # was ended (deleted, or replaced by an edit) has nothing to resume.
            (Task.end_date.is_(None)) | (Task.end_date > today),
        )
        .order_by(Task.id)
    ).all()
    return State(today, user, list(occurrences), list(paused))


def list_tasks(session: Session, user: User, now: datetime | None = None) -> list[Task]:
    """Tasks that are still running (not deleted, not past their end date)."""
    today = user_today(user, now)
    return list(
        session.scalars(
            select(Task)
            .where(
                Task.user_id == user.id,
                Task.deleted_at.is_(None),
                (Task.end_date.is_(None)) | (Task.end_date >= today),
            )
            .order_by(Task.id)
        )
    )


# --- editing and deleting ("just this one" or "this and following") ---


def _cut_series(session: Session, task: Task, from_date: date, now: datetime) -> bool:
    """End a task's series at from_date: drop its pending occurrences from
    that date on, and stop it generating more.

    History is never rewritten. If the occurrence on from_date is already
    resolved (done, missed or done late), it stays and the series ends
    after it. Returns True in that case.
    """
    resolved = (
        session.scalar(
            select(TaskOccurrence.id).where(
                TaskOccurrence.task_id == task.id,
                TaskOccurrence.due_date == from_date,
                TaskOccurrence.status != OccurrenceStatus.PENDING,
            )
        )
        is not None
    )
    pending = session.scalars(
        select(TaskOccurrence).where(
            TaskOccurrence.task_id == task.id,
            TaskOccurrence.due_date >= from_date,
            TaskOccurrence.status == OccurrenceStatus.PENDING,
        )
    ).all()
    for occurrence in pending:
        session.delete(occurrence)

    last_day = from_date if resolved else from_date - timedelta(days=1)
    if last_day < task.start_date:
        task.deleted_at = now  # nothing left worth keeping
    elif task.end_date is None or last_day < task.end_date:
        task.end_date = last_day
    session.flush()
    return resolved


def delete_task(
    session: Session,
    user: User,
    task_id: int,
    scope: Literal["this", "following"],
    occurrence_id: int | None = None,
    now: datetime | None = None,
) -> None:
    """Delete one upcoming occurrence, or a series from a date onward.

    - "this": removes a single pending occurrence (needs occurrence_id).
    - "following": ends the series from the occurrence's date (or today).
    Damage that was already applied is never refunded.
    """
    task = _get_owned_task(session, user, task_id)
    today = user_today(user, now)
    stamp = now or datetime.now(UTC)

    occurrence = None
    if occurrence_id is not None:
        occurrence = session.get(TaskOccurrence, occurrence_id)
        if occurrence is None or occurrence.task_id != task.id:
            raise NotFoundError("Occurrence not found")

    if scope == "this":
        if occurrence is None:
            raise InvalidTaskError("scope 'this' needs an occurrence_id")
        if occurrence.status is not OccurrenceStatus.PENDING:
            raise InvalidTaskError("Only an upcoming occurrence can be deleted")
        session.delete(occurrence)
        session.flush()
        return

    from_date = occurrence.due_date if occurrence is not None else today
    _cut_series(session, task, max(from_date, today), stamp)


def edit_task_following(
    session: Session,
    user: User,
    task_id: int,
    title: str | None = None,
    recurrence_type: RecurrenceType | None = None,
    days_of_week: list[int] | None = None,
    from_date: date | None = None,
    now: datetime | None = None,
) -> Task:
    """Change a task from a date onward, keeping its history untouched.

    The old task ends the day before and a new task carries the changes, so
    past occurrences (and the damage they caused) stay exactly as they were.
    The streak and paused state carry over to the new task.
    """
    task = _get_owned_task(session, user, task_id)
    today = user_today(user, now)
    stamp = now or datetime.now(UTC)
    from_date = from_date or today
    if from_date < today:
        raise InvalidTaskError("Edits apply from today onward")

    new_title = (title if title is not None else task.title).strip()
    if not new_title:
        raise InvalidTaskError("A task needs a title")
    new_type = recurrence_type or task.recurrence_type
    new_days = _validate_recurrence(
        new_type, days_of_week if days_of_week is not None else task.days_of_week
    )

    original_end = task.end_date
    resolved = _cut_series(session, task, from_date, stamp)
    new_start = from_date + timedelta(days=1) if resolved else from_date
    if original_end is not None and new_start > original_end:
        raise InvalidTaskError("Nothing left to edit after that date")

    replacement = Task(
        user_id=user.id,
        title=new_title,
        recurrence_type=new_type,
        days_of_week=new_days,
        start_date=new_start,
        end_date=new_start if new_type is RecurrenceType.ONCE else original_end,
        status=task.status,
        missed_streak=task.missed_streak,
        generated_through=new_start - timedelta(days=1),
    )
    session.add(replacement)
    session.flush()
    _generate_occurrences(session, replacement, today)
    session.flush()
    return replacement
