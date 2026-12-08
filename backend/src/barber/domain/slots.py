from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from barber.domain.time_range import TimeRange


@dataclass(frozen=True, slots=True)
class BookingPolicy:
    slot_step: timedelta = timedelta(minutes=15)
    min_notice: timedelta = timedelta(minutes=30)
    change_cutoff: timedelta = timedelta(hours=2)
    horizon_days: int = 14
    reminders: tuple[timedelta, ...] = (timedelta(hours=24), timedelta(hours=2))


def _aligned(start: datetime, step: timedelta) -> datetime:
    midnight = start.replace(hour=0, minute=0, second=0, microsecond=0)
    steps = -(-(start - midnight) // step)  # ceiling division
    return midnight + steps * step


def _candidates(interval: TimeRange, duration: timedelta, step: timedelta) -> Iterator[TimeRange]:
    start = _aligned(interval.start, step)
    while start + duration <= interval.end:
        yield TimeRange(start, start + duration)
        start += step


def free_slots(
    working: Sequence[TimeRange],
    busy: Sequence[TimeRange],
    duration: timedelta,
    *,
    step: timedelta,
    not_before: datetime,
) -> list[TimeRange]:
    """Start-aligned slots of `duration` inside working time that overlap nothing busy."""
    return [
        slot
        for interval in working
        for slot in _candidates(interval, duration, step)
        if slot.start >= not_before and not any(slot.overlaps(b) for b in busy)
    ]


def fits(slot: TimeRange, working: Sequence[TimeRange], busy: Sequence[TimeRange]) -> bool:
    return any(w.contains(slot) for w in working) and not any(slot.overlaps(b) for b in busy)
