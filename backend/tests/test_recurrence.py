from datetime import date

import pytest

from app.models import RecurrenceType
from app.recurrence import occurrence_dates

R = RecurrenceType


def test_once_returns_only_the_start_date():
    assert occurrence_dates(R.ONCE, date(2026, 12, 14), date(2026, 12, 20)) == [
        date(2026, 12, 14)
    ]


def test_once_in_the_future_returns_nothing_yet():
    assert occurrence_dates(R.ONCE, date(2026, 12, 20), date(2026, 12, 14)) == []


def test_daily_covers_every_day_inclusive():
    dates = occurrence_dates(R.DAILY, date(2026, 12, 10), date(2026, 12, 13))
    assert dates == [date(2026, 12, d) for d in (10, 11, 12, 13)]


def test_weekly_repeats_on_the_start_weekday():
    # 2026-12-07 is a Monday.
    dates = occurrence_dates(R.WEEKLY, date(2026, 12, 7), date(2026, 12, 28))
    assert dates == [date(2026, 12, d) for d in (7, 14, 21, 28)]


def test_specific_days_monday_and_wednesday():
    dates = occurrence_dates(
        R.SPECIFIC_DAYS,
        date(2026, 12, 7),
        date(2026, 12, 16),
        days_of_week=[0, 2],
    )
    assert dates == [date(2026, 12, d) for d in (7, 9, 14, 16)]


def test_specific_days_requires_weekdays():
    with pytest.raises(ValueError):
        occurrence_dates(R.SPECIFIC_DAYS, date(2026, 12, 7), date(2026, 12, 20))


def test_monthly_uses_last_day_in_short_months():
    # Started on the 31st. 2027 is not a leap year, so February ends on the 28th.
    dates = occurrence_dates(R.MONTHLY, date(2027, 1, 31), date(2027, 4, 30))
    assert dates == [
        date(2027, 1, 31),
        date(2027, 2, 28),
        date(2027, 3, 31),
        date(2027, 4, 30),
    ]


def test_end_date_stops_generation():
    dates = occurrence_dates(
        R.DAILY, date(2026, 12, 10), date(2026, 12, 20), end_date=date(2026, 12, 12)
    )
    assert dates == [date(2026, 12, d) for d in (10, 11, 12)]


def test_after_skips_dates_already_generated():
    dates = occurrence_dates(
        R.DAILY, date(2026, 12, 10), date(2026, 12, 13), after=date(2026, 12, 11)
    )
    assert dates == [date(2026, 12, 12), date(2026, 12, 13)]


def test_never_returns_dates_before_start():
    dates = occurrence_dates(
        R.DAILY, date(2026, 12, 10), date(2026, 12, 11), after=date(2026, 1, 1)
    )
    assert dates == [date(2026, 12, 10), date(2026, 12, 11)]
