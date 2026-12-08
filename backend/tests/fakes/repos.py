"""In-memory repositories behaving like the SQL ones where use cases can tell the difference."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal

from barber.application.ports import (
    BarberSchedule,
    BookingFacts,
    OutboxMessage,
    PhoneChallenge,
    StaffAccount,
)
from barber.domain.booking import Booking, Channel
from barber.domain.catalog import Barber, BarberLevel, PriceList, Service
from barber.domain.clients import Client
from barber.domain.errors import SlotTakenError
from barber.domain.schedule import ScheduleException, WeeklyShift
from barber.domain.staff import StaffUser
from barber.domain.time_range import TimeRange
from tests.fakes.store import Store


class FakeCatalog:
    def __init__(self, store: Store) -> None:
        self.s = store

    async def barbers(self, *, include_inactive: bool = False) -> list[Barber]:
        return [b for b in self.s.barbers.values() if include_inactive or b.active]

    async def barber(self, barber_id: int) -> Barber | None:
        return self.s.barbers.get(barber_id)

    async def barber_by_slug(self, slug: str) -> Barber | None:
        return next((b for b in self.s.barbers.values() if b.slug == slug), None)

    async def add_barber(self, barber: Barber) -> Barber:
        added = replace(barber, id=next(self.s.ids))
        self.s.barbers[added.id] = added
        return added

    async def update_barber(self, barber: Barber) -> Barber:
        self.s.barbers[barber.id] = barber
        return barber

    async def services(self, *, include_inactive: bool = False) -> list[Service]:
        return [s for s in self.s.services.values() if include_inactive or s.active]

    async def service(self, service_id: int) -> Service | None:
        return self.s.services.get(service_id)

    async def add_service(self, service: Service) -> Service:
        added = replace(service, id=next(self.s.ids))
        self.s.services[added.id] = added
        return added

    async def update_service(self, service: Service) -> Service:
        self.s.services[service.id] = service
        return service

    async def price_list(self) -> PriceList:
        return self.s.prices

    async def set_multiplier(self, level: BarberLevel, multiplier: Decimal) -> None:
        multipliers = {**self.s.prices.multipliers, level: multiplier}
        self.s.prices = replace(self.s.prices, multipliers=multipliers)

    async def set_override(self, barber_id: int, service_id: int, price: int | None) -> None:
        overrides = dict(self.s.prices.overrides)
        overrides.pop((barber_id, service_id), None)
        if price is not None:
            overrides[barber_id, service_id] = price
        self.s.prices = replace(self.s.prices, overrides=overrides)

    async def mark_auto_assigned(self, barber_id: int, at: datetime) -> None:
        self.s.auto_assigned[barber_id] = at

    async def last_auto_assigned(self) -> dict[int, datetime]:
        return dict(self.s.auto_assigned)


class FakeSchedules:
    def __init__(self, store: Store) -> None:
        self.s = store

    async def schedules(
        self, barber_ids: Sequence[int], date_from: date, date_to: date
    ) -> dict[int, BarberSchedule]:
        del date_from, date_to
        return {
            b: BarberSchedule(self.s.weekly.get(b, []), self.s.exceptions.get(b, []))
            for b in barber_ids
        }

    async def replace_weekly(self, barber_id: int, shifts: Sequence[WeeklyShift]) -> None:
        self.s.weekly[barber_id] = list(shifts)

    async def add_exception(
        self, barber_id: int, exception: ScheduleException
    ) -> ScheduleException:
        added = replace(exception, id=next(self.s.ids))
        self.s.exceptions.setdefault(barber_id, []).append(added)
        return added

    async def delete_exception(self, barber_id: int, exception_id: int) -> bool:
        before = self.s.exceptions.get(barber_id, [])
        self.s.exceptions[barber_id] = [e for e in before if e.id != exception_id]
        return len(before) != len(self.s.exceptions[barber_id])


class FakeBookings:
    """Rejects overlaps like the Postgres exclusion constraint does."""

    def __init__(self, store: Store) -> None:
        self.s = store

    async def get(self, booking_id: int, *, for_update: bool = False) -> Booking | None:
        del for_update
        return self.s.bookings.get(booking_id)

    async def busy(
        self, barber_ids: Sequence[int], window: TimeRange, *, exclude_id: int | None = None
    ) -> dict[int, list[TimeRange]]:
        result: dict[int, list[TimeRange]] = {b: [] for b in barber_ids}
        for b in self.s.bookings.values():
            mine = b.barber_id in result and b.active and b.id != exclude_id
            if mine and b.period.overlaps(window):
                result[b.barber_id].append(b.period)
        return result

    def _guard(self, booking: Booking) -> None:
        for other in self.s.bookings.values():
            same_barber = other.barber_id == booking.barber_id and other.id != booking.id
            if same_barber and other.active and other.period.overlaps(booking.period):
                raise SlotTakenError

    async def add(self, booking: Booking) -> Booking:
        added = replace(booking, id=next(self.s.ids))
        if added.active:
            self._guard(added)
        self.s.bookings[added.id or 0] = added
        return added

    async def update(self, booking: Booking) -> Booking:
        if booking.active:
            self._guard(booking)
        self.s.bookings[booking.id or 0] = booking
        return booking

    async def for_client(self, client_id: int) -> list[Booking]:
        return [b for b in self.s.bookings.values() if b.client_id == client_id]

    async def in_window(self, window: TimeRange, barber_ids: Sequence[int]) -> list[Booking]:
        return [
            b
            for b in self.s.bookings.values()
            if b.barber_id in barber_ids and b.period.overlaps(window)
        ]


class FakeClients:
    def __init__(self, store: Store) -> None:
        self.s = store

    async def get(self, client_id: int) -> Client | None:
        return self.s.clients.get(client_id)

    async def many(self, client_ids: Sequence[int]) -> dict[int, Client]:
        return {c: self.s.clients[c] for c in client_ids if c in self.s.clients}

    async def by_phone(self, phone: str) -> Client | None:
        return next((c for c in self.s.clients.values() if c.phone == phone), None)

    async def add(self, name: str, phone: str) -> Client:
        client = Client(next(self.s.ids), name, phone)
        self.s.clients[client.id] = client
        return client

    async def rename(self, client_id: int, name: str) -> None:
        self.s.clients[client_id] = replace(self.s.clients[client_id], name=name)

    async def by_account(self, channel: Channel, external_id: str) -> Client | None:
        client_id = self.s.accounts.get((channel, external_id))
        return self.s.clients.get(client_id) if client_id else None

    async def link_account(self, client_id: int, channel: Channel, external_id: str) -> None:
        self.s.accounts[channel, external_id] = client_id

    async def accounts(self, client_id: int) -> dict[Channel, str]:
        return {ch: ext for (ch, ext), c in self.s.accounts.items() if c == client_id}


class FakeChallenges:
    def __init__(self, store: Store) -> None:
        self.s = store

    async def add(self, challenge: PhoneChallenge) -> None:
        self.s.challenges[challenge.id] = challenge

    async def get(self, challenge_id: str) -> PhoneChallenge | None:
        return self.s.challenges.get(challenge_id)

    async def save(self, challenge: PhoneChallenge) -> None:
        self.s.challenges[challenge.id] = challenge

    async def count_since(self, phone: str, since: datetime) -> int:
        return sum(
            1 for c in self.s.challenges.values() if c.phone == phone and c.created_at >= since
        )


class FakeOutbox:
    def __init__(self, store: Store) -> None:
        self.s = store

    async def add(self, messages: Sequence[OutboxMessage]) -> None:
        self.s.outbox.extend(replace(m, id=next(self.s.ids)) for m in messages)

    async def cancel_for_booking(self, booking_id: int) -> None:
        self.s.outbox = [m for m in self.s.outbox if m.booking_id != booking_id]

    async def claim_due(self, now: datetime, limit: int) -> list[OutboxMessage]:
        return [m for m in self.s.outbox if m.due_at <= now][:limit]

    async def mark_sent(self, message_id: int, at: datetime) -> None:
        del at
        self.s.outbox = [m for m in self.s.outbox if m.id != message_id]

    async def mark_failed(self, message_id: int, error: str, retry_at: datetime | None) -> None:
        del message_id, error, retry_at


class FakeStaff:
    async def by_login(self, login: str) -> StaffAccount | None:
        del login
        return None

    async def get(self, user_id: int) -> StaffUser | None:
        del user_id
        return None


class FakeStats:
    async def facts(self, window: TimeRange) -> list[BookingFacts]:
        del window
        return []
