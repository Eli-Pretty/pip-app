from datetime import UTC, date, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import services
from app.game_rules import InsufficientSurplusError
from app.models import (
    OccurrenceStatus,
    RecurrenceType,
    Task,
    TaskOccurrence,
    TaskStatus,
)
from tests.conftest import make_user

# 15:00 UTC on Dec 14 is 08:00 in Edmonton on Dec 14 (winter, UTC-7).
NOW = datetime(2026, 12, 14, 15, 0, tzinfo=UTC)


def statuses(session, task):
    rows = session.scalars(
        select(TaskOccurrence)
        .where(TaskOccurrence.task_id == task.id)
        .order_by(TaskOccurrence.due_date)
    ).all()
    return [(o.due_date.day, o.status) for o in rows]


def daily_task_started(session, user, start):
    """Insert a task that already exists in the past (the API forbids creating one)."""
    task = Task(
        user_id=user.id,
        title="Walk",
        recurrence_type=RecurrenceType.DAILY,
        start_date=start,
    )
    session.add(task)
    session.flush()
    return task


# --- refresh ---


def test_refresh_applies_at_most_three_misses_then_pauses(session):
    user = make_user(session)
    task = daily_task_started(session, user, date(2026, 12, 10))

    services.refresh(session, user, NOW)

    # Dec 10-13 missed (4 days), Dec 14 (today) still pending.
    assert statuses(session, task) == [
        (10, OccurrenceStatus.MISSED),
        (11, OccurrenceStatus.MISSED),
        (12, OccurrenceStatus.MISSED),
        (13, OccurrenceStatus.MISSED),
        (14, OccurrenceStatus.PENDING),
    ]
    assert user.pet.health == 250 - 75  # the 4th miss costs nothing
    assert task.missed_streak == 3
    assert task.status is TaskStatus.PAUSED


def test_refresh_is_idempotent(session):
    user = make_user(session)
    daily_task_started(session, user, date(2026, 12, 12))

    services.refresh(session, user, NOW)
    health_after_first = user.pet.health
    services.refresh(session, user, NOW)
    services.refresh(session, user, NOW)

    assert user.pet.health == health_after_first == 250 - 50


def test_refresh_resets_daily_counter_on_a_new_local_day(session):
    user = make_user(session)
    user.completions_today = 5
    user.completions_date = date(2026, 12, 13)

    services.refresh(session, user, NOW)

    assert user.completions_today == 0
    assert user.completions_date == date(2026, 12, 14)


def test_today_uses_the_users_time_zone(session):
    user = make_user(session)
    # 03:00 UTC on Dec 14 is still Dec 13 in Edmonton.
    late_utc = datetime(2026, 12, 14, 3, 0, tzinfo=UTC)
    assert services.user_today(user, late_utc) == date(2026, 12, 13)


# --- create_task ---


def test_new_task_has_an_occurrence_due_today(session):
    user = make_user(session)
    task = services.create_task(session, user, "  Gym  ", RecurrenceType.DAILY, now=NOW)
    assert task.title == "Gym"
    assert statuses(session, task) == [(14, OccurrenceStatus.PENDING)]


def test_cannot_create_a_task_in_the_past(session):
    user = make_user(session)
    with pytest.raises(services.InvalidTaskError):
        services.create_task(
            session,
            user,
            "Old",
            RecurrenceType.ONCE,
            start_date=date(2026, 12, 13),
            now=NOW,
        )


def test_specific_days_requires_valid_weekdays(session):
    user = make_user(session)
    with pytest.raises(services.InvalidTaskError):
        services.create_task(
            session, user, "Gym", RecurrenceType.SPECIFIC_DAYS, now=NOW
        )


# --- complete_occurrence ---


def test_on_time_completion_heals_and_counts(session):
    user = make_user(session)
    task = services.create_task(session, user, "Gym", RecurrenceType.DAILY, now=NOW)
    occurrence = task.occurrences[0]

    services.complete_occurrence(session, user, occurrence.id, NOW)

    assert occurrence.status is OccurrenceStatus.DONE
    assert user.pet.health == 250
    assert user.pet.surplus_points == 5  # full health: overflow becomes surplus
    assert user.completions_today == 1


def test_surplus_stops_after_the_daily_cap(session):
    user = make_user(session)
    user.completions_today = 7
    user.completions_date = date(2026, 12, 14)
    task = services.create_task(session, user, "Gym", RecurrenceType.DAILY, now=NOW)

    services.complete_occurrence(session, user, task.occurrences[0].id, NOW)

    assert user.pet.surplus_points == 0
    assert user.completions_today == 8


def test_completing_when_low_gets_the_buffed_heal(session):
    user = make_user(session)
    user.pet.health = 40
    task = services.create_task(session, user, "Gym", RecurrenceType.DAILY, now=NOW)

    services.complete_occurrence(session, user, task.occurrences[0].id, NOW)

    assert user.pet.health == 78  # 40 + 38


def test_late_completion_has_no_game_effects(session):
    user = make_user(session)
    task = daily_task_started(session, user, date(2026, 12, 13))
    services.refresh(session, user, NOW)
    missed = task.occurrences[0]
    assert missed.status is OccurrenceStatus.MISSED
    health_before = user.pet.health

    services.complete_occurrence(session, user, missed.id, NOW)

    assert missed.status is OccurrenceStatus.DONE_LATE
    assert user.pet.health == health_before
    assert user.pet.surplus_points == 0
    assert user.completions_today == 0
    assert task.missed_streak == 1  # the miss still counts


def test_cannot_complete_twice(session):
    user = make_user(session)
    task = services.create_task(session, user, "Gym", RecurrenceType.DAILY, now=NOW)
    occurrence_id = task.occurrences[0].id
    services.complete_occurrence(session, user, occurrence_id, NOW)

    with pytest.raises(services.AlreadyCompletedError):
        services.complete_occurrence(session, user, occurrence_id, NOW)


def test_cannot_complete_someone_elses_occurrence(session):
    owner = make_user(session, "owner")
    intruder = make_user(session, "intruder")
    task = services.create_task(session, owner, "Gym", RecurrenceType.DAILY, now=NOW)

    with pytest.raises(services.NotFoundError):
        services.complete_occurrence(session, intruder, task.occurrences[0].id, NOW)


def test_completion_resets_streak_but_does_not_unpause(session):
    user = make_user(session)
    task = daily_task_started(session, user, date(2026, 12, 10))
    services.refresh(session, user, NOW)
    assert task.status is TaskStatus.PAUSED

    today_occurrence = [o for o in task.occurrences if o.due_date.day == 14][0]
    services.complete_occurrence(session, user, today_occurrence.id, NOW)

    assert task.missed_streak == 0
    assert task.status is TaskStatus.PAUSED


# --- resume_task ---


def test_resume_unpauses_without_backfilling_the_gap(session):
    user = make_user(session)
    task = daily_task_started(session, user, date(2026, 12, 10))
    services.refresh(session, user, NOW)
    health_after_misses = user.pet.health

    services.resume_task(session, user, task.id, NOW)

    assert task.status is TaskStatus.ACTIVE
    assert task.missed_streak == 0
    services.refresh(session, user, NOW)
    assert user.pet.health == health_after_misses  # resuming costs nothing


# --- purchase_upgrade ---


def test_purchase_upgrade_spends_surplus(session):
    user = make_user(session)
    user.pet.surplus_points = 35

    services.purchase_upgrade(session, user, "large_field")

    assert user.pet.surplus_points == 5
    assert [u.upgrade_key for u in user.pet.upgrades] == ["large_field"]


def test_cannot_buy_the_same_upgrade_twice(session):
    user = make_user(session)
    user.pet.surplus_points = 90
    services.purchase_upgrade(session, user, "chew_toy")

    with pytest.raises(services.AlreadyOwnedError):
        services.purchase_upgrade(session, user, "chew_toy")


def test_cannot_buy_without_enough_surplus(session):
    user = make_user(session)
    user.pet.surplus_points = 10

    with pytest.raises(InsufficientSurplusError):
        services.purchase_upgrade(session, user, "bone_treat")
    assert user.pet.surplus_points == 10


def test_unknown_upgrade_is_rejected(session):
    user = make_user(session)
    user.pet.surplus_points = 100
    with pytest.raises(services.UnknownUpgradeError):
        services.purchase_upgrade(session, user, "jetpack")


# --- database guarantees ---


def test_database_rejects_duplicate_occurrence_dates(session):
    user = make_user(session)
    task = daily_task_started(session, user, date(2026, 12, 14))
    session.add(TaskOccurrence(task_id=task.id, due_date=date(2026, 12, 14)))
    session.add(TaskOccurrence(task_id=task.id, due_date=date(2026, 12, 14)))
    with pytest.raises(IntegrityError):
        session.flush()
