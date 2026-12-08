from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from barber.domain.slots import fits, free_slots
from barber.domain.time_range import TimeRange

TZ = ZoneInfo("Europe/Moscow")
STEP = timedelta(minutes=15)


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 7, hour, minute, tzinfo=TZ)


def starts(slots: list[TimeRange]) -> list[str]:
    return [s.start.strftime("%H:%M") for s in slots]


def test_slots_skip_busy_time_and_respect_duration() -> None:
    working = [TimeRange(at(10), at(12))]
    busy = [TimeRange(at(10, 30), at(11, 15))]
    slots = free_slots(working, busy, timedelta(minutes=30), step=STEP, not_before=at(0))
    assert starts(slots) == ["10:00", "11:15", "11:30"]


def test_slots_align_to_step_and_hide_the_past() -> None:
    working = [TimeRange(at(10, 5), at(11))]
    slots = free_slots(working, [], timedelta(minutes=30), step=STEP, not_before=at(10, 20))
    assert starts(slots) == ["10:30"]


def test_long_service_does_not_fit_a_short_window() -> None:
    working = [TimeRange(at(10), at(10, 45))]
    assert free_slots(working, [], timedelta(hours=1), step=STEP, not_before=at(0)) == []


def test_fits() -> None:
    working = [TimeRange(at(10), at(12))]
    slot = TimeRange(at(11), at(12))
    assert fits(slot, working, [])
    assert not fits(slot, working, [TimeRange(at(11, 30), at(13))])
    assert not fits(TimeRange(at(11, 30), at(12, 30)), working, [])
