from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

from barber.domain.errors import InvalidScheduleError
from barber.domain.time_range import TimeRange


class ExceptionKind(StrEnum):
    DAY_OFF = "day_off"
    VACATION = "vacation"
    BREAK = "break"
    EXTRA_HOURS = "extra_hours"


@dataclass(frozen=True, slots=True)
class WeeklyShift:
    weekday: int  # 0 = Monday
    start: time
    end: time

    def __post_init__(self) -> None:
        if not 0 <= self.weekday <= 6:  # noqa: PLR2004
            raise InvalidScheduleError("День недели должен быть от 0 до 6")
        if self.end <= self.start:
            raise InvalidScheduleError("Смена должна заканчиваться позже, чем начинается")


@dataclass(frozen=True, slots=True)
class ScheduleException:
    kind: ExceptionKind
    date_from: date
    date_to: date
    start_time: time | None = None
    end_time: time | None = None
    note: str = ""
    id: int | None = None

    def __post_init__(self) -> None:
        if self.date_to < self.date_from:
            raise InvalidScheduleError("Дата окончания раньше даты начала")
        if (self.start_time is None) != (self.end_time is None):
            raise InvalidScheduleError("Укажите и начало, и конец, или ни то ни другое")
        if self.kind in {ExceptionKind.BREAK, ExceptionKind.EXTRA_HOURS} and not self.has_times:
            raise InvalidScheduleError("Для перерыва и доп. часов нужно указать время")
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise InvalidScheduleError("Время окончания должно быть позже начала")

    @property
    def has_times(self) -> bool:
        return self.start_time is not None and self.end_time is not None

    def covers(self, day: date) -> bool:
        return self.date_from <= day <= self.date_to


def _at(day: date, at: time, tz: ZoneInfo) -> datetime:
    return datetime.combine(day, at, tzinfo=tz)


def merge(ranges: Iterable[TimeRange]) -> list[TimeRange]:
    merged: list[TimeRange] = []
    for r in sorted(ranges, key=lambda x: x.start):
        if merged and r.start <= merged[-1].end:
            last = merged[-1]
            merged[-1] = TimeRange(last.start, max(last.end, r.end))
        else:
            merged.append(r)
    return merged


def subtract(ranges: Sequence[TimeRange], cut: TimeRange) -> list[TimeRange]:
    result: list[TimeRange] = []
    for r in ranges:
        if not r.overlaps(cut):
            result.append(r)
            continue
        if r.start < cut.start:
            result.append(TimeRange(r.start, cut.start))
        if cut.end < r.end:
            result.append(TimeRange(cut.end, r.end))
    return result


def working_intervals(
    day: date,
    weekly: Iterable[WeeklyShift],
    exceptions: Iterable[ScheduleException],
    tz: ZoneInfo,
) -> list[TimeRange]:
    """Working time of one barber on one day: weekly template, then exceptions."""
    intervals = merge(
        TimeRange(_at(day, s.start, tz), _at(day, s.end, tz))
        for s in weekly
        if s.weekday == day.weekday()
    )
    todays = [e for e in exceptions if e.covers(day)]
    for exc in sorted(todays, key=lambda e: e.kind == ExceptionKind.EXTRA_HOURS):
        if exc.start_time is None or exc.end_time is None:
            intervals = []
            continue
        window = TimeRange(_at(day, exc.start_time, tz), _at(day, exc.end_time, tz))
        if exc.kind == ExceptionKind.EXTRA_HOURS:
            intervals = merge([*intervals, window])
        else:
            intervals = subtract(intervals, window)
    return intervals


def total_minutes(ranges: Iterable[TimeRange]) -> int:
    return int(sum((r.duration for r in ranges), timedelta()).total_seconds() // 60)
