from dataclasses import dataclass, field
from datetime import datetime, timedelta

import pytest

from barber.application.context import ShopContext
from barber.application.dialog import (
    ChannelProfile,
    Chat,
    ContactShared,
    Dialog,
    DialogRunner,
    Event,
    Press,
    Screen,
    ShopInfo,
    Start,
    TextEntered,
)
from barber.application.dialog.profile import MAX, TELEGRAM, VK
from barber.application.dialog.screen import MAX_PAYLOAD_BYTES
from barber.application.dialog.state import DialogState
from barber.domain.assignment import LeastLoaded
from barber.domain.booking import Booking, Channel
from barber.domain.catalog import BarberLevel
from barber.domain.time_range import TimeRange
from tests.fakes import TZ, FakeUowFactory, FixedClock, MemoryDialogStore, Store

SHOP = ShopInfo(
    "БарберПлюс", "Москва, ул. Покровка, 17", "Чистые пруды", "+7 495 123-45-67", "10:00", "22:00"
)
PHONE = "+79161234567"


@dataclass
class Bot:
    """Drives one chat through the dialog and checks every screen fits the messenger."""

    store: Store
    clock: FixedClock
    profile: ChannelProfile
    states: MemoryDialogStore = field(default_factory=MemoryDialogStore)
    chat: Chat = field(default_factory=lambda: Chat("100", "100", "Иван"))
    screen: Screen = field(default_factory=lambda: Screen(""))
    history: list[Screen] = field(default_factory=list)

    @property
    def runner(self) -> DialogRunner:
        ctx = ShopContext(tz=TZ, clock=self.clock)
        dialog = Dialog(FakeUowFactory(self.store), ctx, LeastLoaded(), SHOP, self.profile)
        return DialogRunner(dialog, self.states)

    def state(self) -> DialogState:
        return DialogState.from_dict(
            self.states.states.get((self.profile.channel, self.chat.chat_id))
        )

    async def send(self, event: Event) -> Screen:
        self.screen = await self.runner.process(self.chat, event)
        self.history.append(self.screen)
        assert self.profile.fits(self.screen), self.screen
        assert all(len(b.payload.encode()) <= MAX_PAYLOAD_BYTES for b in self.screen.buttons)
        return self.screen

    async def start(self) -> Screen:
        return await self.send(Start())

    def button(self, label: str) -> str:
        for b in self.screen.buttons:
            if b.label == label or b.label.startswith(label):
                return b.payload
        labels = [b.label for b in self.screen.buttons]
        msg = f"no button {label!r} in {labels}"
        raise AssertionError(msg)

    async def press(self, *labels: str) -> Screen:
        for label in labels:
            await self.send(Press(self.button(label)))
        return self.screen

    async def type(self, text: str) -> Screen:
        return await self.send(TextEntered(text))

    async def contact(self, phone: str = PHONE, *, own: bool = True) -> Screen:
        return await self.send(ContactShared(phone, own=own, name="Иван"))

    @property
    def text(self) -> str:
        """Screen text with non-breaking spaces made plain, for readable assertions."""
        return self.screen.text.replace("\u00a0", " ")

    def labels(self) -> list[str]:
        return [b.label for b in self.screen.buttons]


def add_booking(store: Store, client_id: int, start: datetime, barber: str = "Артём") -> Booking:
    barber_id = next(b.id for b in store.barbers.values() if b.name == barber)
    service = next(iter(store.services.values()))
    period = TimeRange(start, start + timedelta(minutes=service.duration_min))
    booking = Booking(next(store.ids), barber_id, service.id, client_id, period, 2900, Channel.WEB)
    store.bookings[booking.id or 0] = booking
    return booking


def link(store: Store, bot: "Bot") -> int:
    client = store.add_client("Иван", PHONE)
    store.accounts[bot.profile.channel, bot.chat.user_id] = client.id
    return client.id


@pytest.fixture
def store() -> Store:
    store = Store()
    store.add_barber("Артём", BarberLevel.TOP)
    store.add_barber("Егор", BarberLevel.JUNIOR)
    store.add_service("Стрижка", 60, 1800)
    store.add_service("Борода", 30, 1000)
    return store


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock()


@pytest.fixture
def tg(store: Store, clock: FixedClock) -> Bot:
    return Bot(store, clock, TELEGRAM)


@pytest.fixture
def vk(store: Store, clock: FixedClock) -> Bot:
    return Bot(store, clock, VK)


@pytest.fixture
def max_bot(store: Store, clock: FixedClock) -> Bot:
    return Bot(store, clock, MAX)
