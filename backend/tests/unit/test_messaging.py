from datetime import UTC, datetime, timedelta

import pytest

from barber.application.ports import Reminder
from barber.domain.booking import Booking, Channel
from barber.domain.catalog import Barber, BarberLevel, Service
from barber.domain.clients import Client
from barber.domain.time_range import TimeRange
from barber.infrastructure.messaging import DemoCodeSender, LogNotifier

START = datetime(2026, 12, 8, 12, tzinfo=UTC)


async def test_demo_code_sender_never_delivers() -> None:
    assert await DemoCodeSender().send("+79990000000", "1234") is False


async def test_log_notifier_masks_the_phone(caplog: pytest.LogCaptureFixture) -> None:
    reminder = Reminder(
        client=Client(1, "Иван", "+79990000000"),
        booking=Booking(
            7, 1, 1, 1, TimeRange(START, START + timedelta(hours=1)), 1800, Channel.WEB
        ),
        barber=Barber(1, "artem", "Артём", BarberLevel.TOP),
        service=Service(1, "haircut", "Стрижка", 60, 1800),
        kind="reminder_2h",
    )
    with caplog.at_level("INFO"):
        await LogNotifier().notify("+79990000000", reminder)
    assert "+7999***" in caplog.text
    assert "+79990000000" not in caplog.text
