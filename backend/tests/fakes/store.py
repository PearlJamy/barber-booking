"""Shared in-memory "database" for the fake unit of work."""

import itertools
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, time
from zoneinfo import ZoneInfo

from barber.application.ports import OutboxMessage, PhoneChallenge
from barber.domain.booking import Booking, Channel
from barber.domain.catalog import Barber, BarberLevel, PriceList, Service
from barber.domain.clients import Client
from barber.domain.schedule import ScheduleException, WeeklyShift

TZ = ZoneInfo("Europe/Moscow")
NOW = datetime(2026, 12, 7, 9, 0, tzinfo=TZ)  # Monday


class FixedClock:
    def __init__(self, now: datetime = NOW) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current


@dataclass
class Store:
    """Shared "database" behind every FakeUnitOfWork of one test."""

    barbers: dict[int, Barber] = field(default_factory=dict)
    services: dict[int, Service] = field(default_factory=dict)
    weekly: dict[int, list[WeeklyShift]] = field(default_factory=dict)
    exceptions: dict[int, list[ScheduleException]] = field(default_factory=dict)
    bookings: dict[int, Booking] = field(default_factory=dict)
    clients: dict[int, Client] = field(default_factory=dict)
    accounts: dict[tuple[Channel, str], int] = field(default_factory=dict)
    challenges: dict[str, PhoneChallenge] = field(default_factory=dict)
    outbox: list[OutboxMessage] = field(default_factory=list)
    prices: PriceList = field(default_factory=PriceList)
    auto_assigned: dict[int, datetime] = field(default_factory=dict)
    ids: Iterator[int] = field(default_factory=lambda: itertools.count(1))
    commits: int = 0

    def add_barber(self, name: str, level: BarberLevel = BarberLevel.MIDDLE) -> Barber:
        barber = Barber(next(self.ids), name.lower(), name, level)
        self.barbers[barber.id] = barber
        self.weekly[barber.id] = [WeeklyShift(d, time(10), time(20)) for d in range(7)]
        return barber

    def add_client(self, name: str, phone: str) -> Client:
        client = Client(next(self.ids), name, phone)
        self.clients[client.id] = client
        return client

    def add_service(self, name: str, minutes: int = 60, price: int = 1800) -> Service:
        service = Service(next(self.ids), name.lower(), name, minutes, price)
        self.services[service.id] = service
        return service
