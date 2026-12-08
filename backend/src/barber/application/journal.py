from dataclasses import dataclass
from datetime import date

from barber.application.availability import Availability
from barber.application.context import ShopContext
from barber.application.ports import UnitOfWork
from barber.domain.assignment import LeastLoaded
from barber.domain.booking import Booking
from barber.domain.catalog import Barber, Service
from barber.domain.clients import Client
from barber.domain.staff import Permission, StaffUser
from barber.domain.time_range import TimeRange


@dataclass(frozen=True, slots=True)
class JournalEntry:
    booking: Booking
    client: Client
    service: Service


@dataclass(frozen=True, slots=True)
class DayJournal:
    day: date
    barbers: list[Barber]
    working: dict[int, list[TimeRange]]
    entries: list[JournalEntry]


class Journal:
    def __init__(self, uow: UnitOfWork, ctx: ShopContext, staff: StaffUser) -> None:
        self._uow = uow
        self._ctx = ctx
        self._staff = staff

    async def day(self, day: date) -> DayJournal:
        barbers = await self._uow.catalog.barbers()
        if not self._staff.can(Permission.JOURNAL_ALL):
            barbers = [b for b in barbers if b.id == self._staff.barber_id]
        ids = [b.id for b in barbers]
        plan = (await Availability(self._uow, self._ctx, LeastLoaded()).plans(ids, [day]))[day]
        bookings = await self._uow.bookings.in_window(self._ctx.day_window(day), ids)
        clients = await self._uow.clients.many([b.client_id for b in bookings])
        services = {s.id: s for s in await self._uow.catalog.services(include_inactive=True)}
        entries = [
            JournalEntry(b, clients[b.client_id], services[b.service_id])
            for b in bookings
            if b.client_id in clients and b.service_id in services
        ]
        return DayJournal(day, barbers, plan.working, entries)
