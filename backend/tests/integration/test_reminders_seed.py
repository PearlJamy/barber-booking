from datetime import timedelta

import pytest
from sqlalchemy import func, select

from barber.application.ports import Reminder
from barber.application.reminders import ReminderDispatcher
from barber.domain.booking import Channel
from barber.entrypoints import cli
from barber.infrastructure.container import Container
from barber.infrastructure.db import models as m
from barber.infrastructure.db.engine import make_session_factory
from barber.infrastructure.seed import is_seeded, reset, seed
from barber.infrastructure.settings import get_settings
from tests.integration.world import NOW, TZ, World, at

pytestmark = pytest.mark.integration


class Recorder:
    def __init__(self, *, fail: bool = False) -> None:
        self.sent: list[tuple[str, str]] = []
        self.fail = fail

    async def notify(self, external_id: str, reminder: Reminder) -> None:
        if self.fail:
            raise RuntimeError("chat unavailable")
        self.sent.append((external_id, reminder.kind))


async def _queue(container: Container, world: World, channel: Channel) -> int:
    client = await world.add_client()
    booking = await world.add_booking(world.artem, at(1, 12), client_id=client, channel=channel)
    async with make_session_factory(container.engine)() as s:
        s.add(m.ClientAccountRow(channel="telegram", external_id="tg-42", client_id=client))
        s.add(
            m.OutboxRow(
                booking_id=booking,
                client_id=client,
                channel=channel,
                kind="reminder_24h",
                due_at=NOW - timedelta(minutes=1),
            )
        )
        await s.commit()
    return client


async def _outbox(container: Container) -> m.OutboxRow:
    async with make_session_factory(container.engine)() as s:
        return (await s.scalars(select(m.OutboxRow))).one()


async def test_reminder_goes_to_linked_messenger(container: Container, world: World) -> None:
    await _queue(container, world, Channel.WEB)
    telegram, fallback = Recorder(), Recorder()
    dispatcher = ReminderDispatcher(
        container.uow, container.ctx, {Channel.TELEGRAM: telegram}, fallback
    )
    assert await dispatcher.run_once() == 1
    assert telegram.sent == [("tg-42", "reminder_24h")]
    assert fallback.sent == []
    assert (await _outbox(container)).status == "sent"
    assert await dispatcher.run_once() == 0


async def test_reminder_falls_back_and_retries(container: Container, world: World) -> None:
    await _queue(container, world, Channel.VK)
    broken = ReminderDispatcher(container.uow, container.ctx, {}, Recorder(fail=True))
    await broken.run_once()
    row = await _outbox(container)
    assert (row.status, row.attempts) == ("pending", 1)
    assert row.due_at > NOW
    fallback = Recorder()
    later = ReminderDispatcher(container.uow, container.ctx, {}, fallback)
    assert await later.run_once() == 0
    assert fallback.sent == []


async def test_seed_builds_a_believable_shop(container: Container) -> None:
    async with make_session_factory(container.engine)() as s:
        assert not await is_seeded(s)
        await seed(s, NOW.date(), TZ)
        assert await is_seeded(s)
        bookings = await s.scalar(select(func.count()).select_from(m.BookingRow))
        statuses = set((await s.scalars(select(m.BookingRow.status).distinct())).all())
        assert bookings is not None
        assert bookings > 500
        assert statuses == {"confirmed", "completed", "cancelled", "no_show"}
        await reset(s)
        await s.commit()
        assert not await is_seeded(s)


async def test_cli_seed_is_idempotent(
    container: Container, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BARBER_DATABASE_URL", container.settings.database_url)
    get_settings.cache_clear()
    await cli.run_seed(force_reset=False)
    await cli.run_seed(force_reset=False)
    await cli.run_seed(force_reset=True)
    monkeypatch.setenv("BARBER_DEMO_MODE", "false")
    get_settings.cache_clear()
    await cli.run_seed(force_reset=True, demo_only=True)
    async with make_session_factory(container.engine)() as s:
        assert await s.scalar(select(func.count()).select_from(m.BarberRow)) == 5
    get_settings.cache_clear()
