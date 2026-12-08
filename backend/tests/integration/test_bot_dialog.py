from dataclasses import dataclass, field

import pytest
from sqlalchemy import func, select

from barber.application.dialog import (
    Chat,
    ContactShared,
    DialogRunner,
    Event,
    Press,
    Screen,
    Start,
)
from barber.application.dialog.profile import TELEGRAM
from barber.infrastructure.bots import build_runner
from barber.infrastructure.container import Container
from barber.infrastructure.db import models as m
from barber.infrastructure.db.base import Base
from barber.infrastructure.db.engine import make_session_factory
from barber.infrastructure.db.repositories.dialogs import SqlDialogStore
from tests.integration.world import World, at

pytestmark = pytest.mark.integration


@dataclass
class Conversation:
    runner: DialogRunner
    chat: Chat = field(default_factory=lambda: Chat("555", "555", "Иван"))
    screen: Screen = field(default_factory=lambda: Screen(""))

    async def send(self, event: Event) -> Screen:
        self.screen = await self.runner.process(self.chat, event)
        return self.screen

    async def press(self, *labels: str) -> Screen:
        for label in labels:
            payload = next(b.payload for b in self.screen.buttons if b.label.startswith(label))
            await self.send(Press(payload))
        return self.screen


async def _count(container: Container, model: type[Base], **where: object) -> int:
    query = select(func.count()).select_from(model).filter_by(**where)
    async with make_session_factory(container.engine)() as session:
        return await session.scalar(query) or 0


async def test_dialog_state_survives_between_updates(container: Container) -> None:
    store = SqlDialogStore(make_session_factory(container.engine))
    assert await store.load("telegram", "1") is None
    await store.save("telegram", "1", {"v": 1, "step": "menu"})
    await store.save("telegram", "1", {"v": 1, "step": "my"})
    assert await store.load("telegram", "1") == {"v": 1, "step": "my"}
    assert await store.load("vk", "1") is None


async def test_book_and_cancel_through_the_bot(container: Container, world: World) -> None:
    talk = Conversation(build_runner(container, TELEGRAM))
    await talk.send(Start())
    await talk.press("Записаться", "К мастеру", "Артём", "Стрижка", "Завтра", "12:00", "Записаться")
    assert talk.screen.request_contact
    done = await talk.send(ContactShared("+7 916 123-45-67", own=True, name="Иван"))
    assert done.text.startswith("Вы записаны.")
    assert await _count(container, m.BookingRow, barber_id=world.artem, channel="telegram") == 1
    assert await _count(container, m.ClientAccountRow, channel="telegram", external_id="555") == 1
    assert await _count(container, m.OutboxRow) == 2
    await talk.press("Мои записи", "Завтра 12:00", "Отменить", "Да, отменить")
    assert talk.screen.text.startswith("Запись отменена.")
    assert await _count(container, m.BookingRow, status="cancelled") == 1
    assert await _count(container, m.DialogSessionRow, channel="telegram", chat_id="555") == 1


async def test_slot_taken_meanwhile_on_postgres(container: Container, world: World) -> None:
    talk = Conversation(build_runner(container, TELEGRAM))
    await talk.send(Start())
    await talk.press("Мои записи", "Указать телефон")
    await talk.send(ContactShared("+79161234567", own=True))
    await talk.press("Записаться", "К мастеру", "Егор", "Стрижка", "Завтра", "12:00")
    await world.add_booking(world.egor, at(1, 12))
    taken = await talk.press("Записаться")
    assert taken.text.startswith("Это время уже заняли.")
    assert "12:00" not in [b.label for b in taken.buttons]
    assert await _count(container, m.BookingRow, channel="telegram") == 0
