"""Pure recurrence logic: which dates does a task fall on?

No database or clock in here. Give it a rule and a date range and it
returns dates, which makes every rule easy to test.
"""

import calendar
from datetime import date, timedelta

from app.models import RecurrenceType


def _matches(
    d: date,
    recurrence_type: RecurrenceType,
    start_date: date,
    days_of_week: list[int] | None,
) -> bool:
    if recurrence_type is RecurrenceType.ONCE:
        return d == start_date
    if recurrence_type is RecurrenceType.DAILY:
        return True
    if recurrence_type is RecurrenceType.WEEKLY:
        # Same weekday as the start date, every 7 days.
        return (d - start_date).days % 7 == 0
    if recurrence_type is RecurrenceType.SPECIFIC_DAYS:
        return d.weekday() in (days_of_week or [])
    if recurrence_type is RecurrenceType.MONTHLY:
        # Same day of the month as the start date. In shorter months, fall
        # back to the last day (a task starting on the 31st runs Feb 28).
        last_day = calendar.monthrange(d.year, d.month)[1]
        return d.day == min(start_date.day, last_day)
    raise ValueError(f"Unknown recurrence type: {recurrence_type}")


def occurrence_dates(
    recurrence_type: RecurrenceType,
    start_date: date,
    up_to: date,
    days_of_week: list[int] | None = None,
    end_date: date | None = None,
    after: date | None = None,
) -> list[date]:
    """Return the due dates in (after, up_to], never before start_date.

    `after` lets a caller ask only for dates it has not generated yet.
    """
    if recurrence_type is RecurrenceType.SPECIFIC_DAYS and not days_of_week:
        raise ValueError("specific_days recurrence needs at least one weekday")

    first = start_date if after is None else max(start_date, after + timedelta(days=1))
    last = up_to if end_date is None else min(up_to, end_date)

    dates = []
    current = first
    while current <= last:
        if _matches(current, recurrence_type, start_date, days_of_week):
            dates.append(current)
        current += timedelta(days=1)
    return dates
