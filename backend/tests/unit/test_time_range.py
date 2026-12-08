from datetime import UTC, datetime, timedelta

import pytest

from barber.domain.time_range import TimeRange

T0 = datetime(2026, 1, 10, 10, 0, tzinfo=UTC)


def span(start_min: int, end_min: int) -> TimeRange:
    return TimeRange(T0 + timedelta(minutes=start_min), T0 + timedelta(minutes=end_min))


def test_duration() -> None:
    assert span(0, 45).duration == timedelta(minutes=45)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (span(0, 30), span(15, 45), True),
        (span(0, 30), span(30, 60), False),
        (span(0, 60), span(10, 20), True),
        (span(30, 60), span(0, 30), False),
    ],
)
def test_overlaps(a: TimeRange, b: TimeRange, *, expected: bool) -> None:
    assert a.overlaps(b) is expected
    assert b.overlaps(a) is expected


def test_contains() -> None:
    assert span(0, 60).contains(span(10, 60))
    assert not span(0, 60).contains(span(30, 90))


def test_rejects_empty_or_inverted() -> None:
    with pytest.raises(ValueError, match="after start"):
        span(30, 30)


def test_rejects_naive_datetimes() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        TimeRange(datetime(2026, 1, 1, 10), datetime(2026, 1, 1, 11))  # noqa: DTZ001
