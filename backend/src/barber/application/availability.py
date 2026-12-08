from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from barber.application.context import ShopContext
from barber.application.ports import UnitOfWork
from barber.domain.assignment import BarberPicker, Candidate
from barber.domain.catalog import Barber, Service
from barber.domain.errors import NotFoundError
from barber.domain.schedule import working_intervals
from barber.domain.slots import free_slots
from barber.domain.time_range import TimeRange


@dataclass(frozen=True, slots=True)
class Slot:
    period: TimeRange
    barber_ids: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class NearestSlot:
    period: TimeRange
    barber: Barber
    price: int


@dataclass(frozen=True, slots=True)
class NearestQuery:
    service_id: int
    date_from: date
    date_to: date
    time_from: time | None = None
    time_to: time | None = None
    barber_id: int | None = None
    limit: int = 30

    def accepts(self, start: datetime, duration: timedelta) -> bool:
        """The visit must fit inside the requested time of day."""
        begins, ends = start.time(), (start + duration).time()
        if self.time_from and begins < self.time_from:
            return False
        return not (self.time_to and (ends > self.time_to or ends < begins))


@dataclass(frozen=True, slots=True)
class DayPlan:
    """Working time and busy time of each barber on one day."""

    working: dict[int, list[TimeRange]]
    busy: dict[int, list[TimeRange]]

    def booked_minutes(self, barber_id: int) -> int:
        busy = self.busy.get(barber_id, [])
        return sum(int(b.duration.total_seconds() // 60) for b in busy)


class Availability:
    def __init__(self, uow: UnitOfWork, ctx: ShopContext, picker: BarberPicker) -> None:
        self._uow = uow
        self._ctx = ctx
        self._picker = picker

    async def service(self, service_id: int) -> Service:
        service = await self._uow.catalog.service(service_id)
        if service is None or not service.active:
            raise NotFoundError("Услуга не найдена")
        return service

    async def barbers(self, barber_id: int | None) -> list[Barber]:
        barbers = await self._uow.catalog.barbers()
        if barber_id is None:
            return barbers
        chosen = [b for b in barbers if b.id == barber_id]
        if not chosen:
            raise NotFoundError("Мастер не найден")
        return chosen

    async def plans(
        self, barber_ids: Sequence[int], days: Sequence[date], *, exclude_booking: int | None = None
    ) -> dict[date, DayPlan]:
        if not days:
            return {}
        schedules = await self._uow.schedules.schedules(barber_ids, days[0], days[-1])
        window = self._ctx.day_window(days[0], days[-1])
        busy = await self._uow.bookings.busy(barber_ids, window, exclude_id=exclude_booking)
        plans: dict[date, DayPlan] = {}
        for day in days:
            day_window = self._ctx.day_window(day)
            working = {
                b: working_intervals(day, s.weekly, s.exceptions, self._ctx.tz)
                for b, s in schedules.items()
            }
            day_busy = {b: [r for r in rs if r.overlaps(day_window)] for b, rs in busy.items()}
            plans[day] = DayPlan(working, day_busy)
        return plans

    def free(self, plan: DayPlan, barber_id: int, duration: timedelta) -> list[TimeRange]:
        return free_slots(
            plan.working.get(barber_id, []),
            plan.busy.get(barber_id, []),
            duration,
            step=self._ctx.policy.slot_step,
            not_before=self._ctx.now() + self._ctx.policy.min_notice,
        )

    async def day_slots(self, service_id: int, day: date, barber_id: int | None) -> list[Slot]:
        service = await self.service(service_id)
        barbers = await self.barbers(barber_id)
        if day not in self._ctx.horizon():
            return []
        plan = (await self.plans([b.id for b in barbers], [day]))[day]
        duration = timedelta(minutes=service.duration_min)
        by_start: dict[TimeRange, list[int]] = {}
        for barber in barbers:
            for slot in self.free(plan, barber.id, duration):
                by_start.setdefault(slot, []).append(barber.id)
        return [
            Slot(p, tuple(ids)) for p, ids in sorted(by_start.items(), key=lambda i: i[0].start)
        ]

    async def days(self, service_id: int, barber_id: int | None) -> list[tuple[date, bool]]:
        service = await self.service(service_id)
        barbers = await self.barbers(barber_id)
        days = self._ctx.horizon()
        plans = await self.plans([b.id for b in barbers], days)
        duration = timedelta(minutes=service.duration_min)
        return [(day, any(self.free(plans[day], b.id, duration) for b in barbers)) for day in days]

    async def next_free(self, barbers: Sequence[Barber], minutes: int) -> dict[int, datetime]:
        days = self._ctx.horizon()
        plans = await self.plans([b.id for b in barbers], days)
        result: dict[int, datetime] = {}
        for barber in barbers:
            for day in days:
                slots = self.free(plans[day], barber.id, timedelta(minutes=minutes))
                if slots:
                    result[barber.id] = slots[0].start
                    break
        return result

    async def nearest(self, q: NearestQuery) -> list[NearestSlot]:
        service = await self.service(q.service_id)
        barbers = {b.id: b for b in await self.barbers(q.barber_id)}
        days = [d for d in self._ctx.horizon() if q.date_from <= d <= q.date_to]
        plans = await self.plans(list(barbers), days)
        prices = await self._uow.catalog.price_list()
        rotation = await self._uow.catalog.last_auto_assigned()
        duration = timedelta(minutes=service.duration_min)
        result: list[NearestSlot] = []
        for day in days:
            plan = plans[day]
            free = {b: self.free(plan, b, duration) for b in barbers}
            starts = sorted({s for slots in free.values() for s in slots}, key=lambda s: s.start)
            for slot in (s for s in starts if q.accepts(self._ctx.local(s.start), duration)):
                candidates = [
                    Candidate(b, plan.booked_minutes(b), rotation.get(b))
                    for b, slots in free.items()
                    if slot in slots
                ]
                barber = barbers[self._picker.order(candidates)[0]]
                result.append(NearestSlot(slot, barber, prices.price(service, barber)))
                if len(result) >= q.limit:
                    return result
        return result
