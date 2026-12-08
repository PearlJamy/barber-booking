"""Ports implemented by infrastructure. Use cases depend only on these protocols."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from types import TracebackType
from typing import Protocol, Self

from barber.domain.booking import Booking, Channel
from barber.domain.catalog import Barber, BarberLevel, PriceList, Service
from barber.domain.clients import Client
from barber.domain.schedule import ScheduleException, WeeklyShift
from barber.domain.staff import StaffUser
from barber.domain.time_range import TimeRange


class Clock(Protocol):
    def now(self) -> datetime: ...


class CatalogRepository(Protocol):
    async def barbers(self, *, include_inactive: bool = False) -> list[Barber]: ...
    async def barber(self, barber_id: int) -> Barber | None: ...
    async def barber_by_slug(self, slug: str) -> Barber | None: ...
    async def add_barber(self, barber: Barber) -> Barber: ...
    async def update_barber(self, barber: Barber) -> Barber: ...
    async def services(self, *, include_inactive: bool = False) -> list[Service]: ...
    async def service(self, service_id: int) -> Service | None: ...
    async def add_service(self, service: Service) -> Service: ...
    async def update_service(self, service: Service) -> Service: ...
    async def price_list(self) -> PriceList: ...
    async def set_multiplier(self, level: BarberLevel, multiplier: Decimal) -> None: ...
    async def set_override(self, barber_id: int, service_id: int, price: int | None) -> None: ...
    async def mark_auto_assigned(self, barber_id: int, at: datetime) -> None: ...
    async def last_auto_assigned(self) -> dict[int, datetime]: ...


@dataclass(frozen=True, slots=True)
class BarberSchedule:
    weekly: list[WeeklyShift]
    exceptions: list[ScheduleException]


class ScheduleRepository(Protocol):
    async def schedules(
        self, barber_ids: Sequence[int], date_from: date, date_to: date
    ) -> dict[int, BarberSchedule]: ...
    async def replace_weekly(self, barber_id: int, shifts: Sequence[WeeklyShift]) -> None: ...
    async def add_exception(
        self, barber_id: int, exception: ScheduleException
    ) -> ScheduleException: ...
    async def delete_exception(self, barber_id: int, exception_id: int) -> bool: ...


class BookingRepository(Protocol):
    async def get(self, booking_id: int, *, for_update: bool = False) -> Booking | None: ...
    async def busy(
        self, barber_ids: Sequence[int], window: TimeRange, *, exclude_id: int | None = None
    ) -> dict[int, list[TimeRange]]: ...
    async def add(self, booking: Booking) -> Booking:
        """Raises SlotTakenError when the database rejects an overlap."""
        ...

    async def update(self, booking: Booking) -> Booking:
        """Raises SlotTakenError when the database rejects an overlap."""
        ...

    async def for_client(self, client_id: int) -> list[Booking]: ...
    async def in_window(self, window: TimeRange, barber_ids: Sequence[int]) -> list[Booking]: ...


class ClientRepository(Protocol):
    async def get(self, client_id: int) -> Client | None: ...
    async def many(self, client_ids: Sequence[int]) -> dict[int, Client]: ...
    async def by_phone(self, phone: str) -> Client | None: ...
    async def add(self, name: str, phone: str) -> Client: ...
    async def rename(self, client_id: int, name: str) -> None: ...
    async def by_account(self, channel: Channel, external_id: str) -> Client | None: ...
    async def link_account(self, client_id: int, channel: Channel, external_id: str) -> None: ...
    async def accounts(self, client_id: int) -> dict[Channel, str]: ...


@dataclass(frozen=True, slots=True)
class PhoneChallenge:
    id: str
    phone: str
    code_hash: str
    created_at: datetime
    expires_at: datetime
    attempts: int = 0
    consumed: bool = False


class ChallengeRepository(Protocol):
    async def add(self, challenge: PhoneChallenge) -> None: ...
    async def get(self, challenge_id: str) -> PhoneChallenge | None: ...
    async def save(self, challenge: PhoneChallenge) -> None: ...
    async def count_since(self, phone: str, since: datetime) -> int: ...


@dataclass(frozen=True, slots=True)
class OutboxMessage:
    id: int | None
    booking_id: int | None
    client_id: int
    channel: Channel
    kind: str
    due_at: datetime
    attempts: int = 0


class Outbox(Protocol):
    async def add(self, messages: Sequence[OutboxMessage]) -> None: ...
    async def cancel_for_booking(self, booking_id: int) -> None: ...
    async def claim_due(self, now: datetime, limit: int) -> list[OutboxMessage]: ...
    async def mark_sent(self, message_id: int, at: datetime) -> None: ...
    async def mark_failed(self, message_id: int, error: str, retry_at: datetime | None) -> None: ...


@dataclass(frozen=True, slots=True)
class StaffAccount:
    user: StaffUser
    password_hash: str
    active: bool = True


class StaffRepository(Protocol):
    async def by_login(self, login: str) -> StaffAccount | None: ...
    async def get(self, user_id: int) -> StaffUser | None: ...


@dataclass(frozen=True, slots=True)
class BookingFacts:
    """One booking row for statistics."""

    barber_id: int
    service_id: int
    client_id: int
    start: datetime
    minutes: int
    price: int
    status: str
    channel: Channel
    first_visit: bool


class StatsSource(Protocol):
    async def facts(self, window: TimeRange) -> list[BookingFacts]: ...


class UnitOfWork(Protocol):
    @property
    def catalog(self) -> CatalogRepository: ...
    @property
    def schedules(self) -> ScheduleRepository: ...
    @property
    def bookings(self) -> BookingRepository: ...
    @property
    def clients(self) -> ClientRepository: ...
    @property
    def challenges(self) -> ChallengeRepository: ...
    @property
    def outbox(self) -> Outbox: ...
    @property
    def staff(self) -> StaffRepository: ...
    @property
    def stats(self) -> StatsSource: ...

    async def __aenter__(self) -> Self: ...
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...
    async def commit(self) -> None: ...


class UnitOfWorkFactory(Protocol):
    def __call__(self) -> UnitOfWork: ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...
    def verify(self, password: str, hashed: str) -> bool: ...


class CodeSender(Protocol):
    """Delivers a one-time code to a phone. The demo implementation sends nothing."""

    async def send(self, phone: str, code: str) -> bool:
        """Returns True when the code was really delivered (so it must not be shown)."""
        ...


@dataclass(frozen=True, slots=True)
class Reminder:
    client: Client
    booking: Booking
    barber: Barber
    service: Service
    kind: str


class Notifier(Protocol):
    """Delivers a message to a client in one channel (bot chat, SMS)."""

    async def notify(self, external_id: str, reminder: Reminder) -> None: ...
