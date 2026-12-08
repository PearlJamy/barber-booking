from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from barber.domain.booking import Booking, BookingStatus, Channel, ensure_bookable
from barber.domain.errors import ChangeWindowClosedError, InvalidTransitionError, TooLateError
from barber.domain.slots import BookingPolicy
from barber.domain.time_range import TimeRange

TZ = ZoneInfo("Europe/Moscow")
NOW = datetime(2026, 12, 7, 9, 0, tzinfo=TZ)
POLICY = BookingPolicy()


def booking(start: datetime, status: BookingStatus = BookingStatus.CONFIRMED) -> Booking:
    return Booking(
        id=1,
        barber_id=1,
        service_id=1,
        client_id=1,
        period=TimeRange(start, start + timedelta(hours=1)),
        price=1800,
        channel=Channel.WEB,
        status=status,
    )


def test_client_can_change_until_two_hours_before() -> None:
    b = booking(NOW + timedelta(hours=2))
    b.ensure_changeable(NOW, POLICY)
    assert b.changeable_until(POLICY) == NOW
    with pytest.raises(ChangeWindowClosedError):
        b.ensure_changeable(NOW + timedelta(minutes=1), POLICY)


def test_only_confirmed_bookings_change() -> None:
    with pytest.raises(InvalidTransitionError):
        booking(NOW + timedelta(days=1), BookingStatus.CANCELLED).ensure_changeable(NOW, POLICY)


def test_status_machine() -> None:
    b = booking(NOW - timedelta(hours=1))
    assert b.with_status(BookingStatus.NO_SHOW, NOW).status == BookingStatus.NO_SHOW
    done = b.with_status(BookingStatus.COMPLETED, NOW)
    assert done.with_status(BookingStatus.NO_SHOW, NOW).status == BookingStatus.NO_SHOW
    cancelled = b.with_status(BookingStatus.CANCELLED, NOW)
    assert not cancelled.active
    with pytest.raises(InvalidTransitionError):
        cancelled.with_status(BookingStatus.COMPLETED, NOW)


def test_visit_outcome_only_after_start() -> None:
    with pytest.raises(InvalidTransitionError):
        booking(NOW + timedelta(hours=1)).with_status(BookingStatus.NO_SHOW, NOW)


def test_bookable_window() -> None:
    ensure_bookable(NOW + timedelta(minutes=30), NOW, POLICY)
    with pytest.raises(TooLateError):
        ensure_bookable(NOW + timedelta(minutes=29), NOW, POLICY)
    with pytest.raises(TooLateError):
        ensure_bookable(NOW + timedelta(days=15), NOW, POLICY)
