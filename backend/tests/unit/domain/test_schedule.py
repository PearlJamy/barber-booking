from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from barber.domain.errors import InvalidScheduleError
from barber.domain.schedule import (
    ExceptionKind,
    ScheduleException,
    WeeklyShift,
    total_minutes,
    working_intervals,
)
from barber.domain.time_range import TimeRange

TZ = ZoneInfo("Europe/Moscow")
MONDAY = date(2026, 12, 7)
WEEKLY = [WeeklyShift(0, time(10), time(14)), WeeklyShift(0, time(15), time(20))]


def at(hour: int, minute: int = 0, day: date = MONDAY) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=TZ)


def test_weekly_template_applies_to_its_weekday_only() -> None:
    assert working_intervals(MONDAY, WEEKLY, [], TZ) == [
        TimeRange(at(10), at(14)),
        TimeRange(at(15), at(20)),
    ]
    tuesday = date(2026, 12, 8)
    assert working_intervals(tuesday, WEEKLY, [], TZ) == []


def test_overlapping_shifts_merge() -> None:
    shifts = [WeeklyShift(0, time(10), time(14)), WeeklyShift(0, time(13), time(16))]
    assert working_intervals(MONDAY, shifts, [], TZ) == [TimeRange(at(10), at(16))]


@pytest.mark.parametrize("kind", [ExceptionKind.DAY_OFF, ExceptionKind.VACATION])
def test_whole_day_absence_clears_the_day(kind: ExceptionKind) -> None:
    exc = ScheduleException(kind, date(2026, 12, 6), date(2026, 12, 9))
    assert working_intervals(MONDAY, WEEKLY, [exc], TZ) == []


def test_break_cuts_a_hole() -> None:
    exc = ScheduleException(ExceptionKind.BREAK, MONDAY, MONDAY, time(11), time(12))
    assert working_intervals(MONDAY, WEEKLY, [exc], TZ) == [
        TimeRange(at(10), at(11)),
        TimeRange(at(12), at(14)),
        TimeRange(at(15), at(20)),
    ]


def test_extra_hours_extend_even_a_day_off() -> None:
    off = ScheduleException(ExceptionKind.DAY_OFF, MONDAY, MONDAY)
    extra = ScheduleException(ExceptionKind.EXTRA_HOURS, MONDAY, MONDAY, time(12), time(16))
    assert working_intervals(MONDAY, WEEKLY, [extra, off], TZ) == [TimeRange(at(12), at(16))]


def test_total_minutes() -> None:
    assert total_minutes(working_intervals(MONDAY, WEEKLY, [], TZ)) == 9 * 60


@pytest.mark.parametrize(
    "build",
    [
        lambda: WeeklyShift(7, time(10), time(11)),
        lambda: WeeklyShift(0, time(11), time(10)),
        lambda: ScheduleException(ExceptionKind.DAY_OFF, MONDAY, date(2026, 12, 1)),
        lambda: ScheduleException(ExceptionKind.BREAK, MONDAY, MONDAY),
        lambda: ScheduleException(ExceptionKind.DAY_OFF, MONDAY, MONDAY, time(10), None),
        lambda: ScheduleException(ExceptionKind.BREAK, MONDAY, MONDAY, time(12), time(11)),
    ],
)
def test_invalid_schedules_are_rejected(build: object) -> None:
    with pytest.raises(InvalidScheduleError):
        build()  # type: ignore[operator]
