from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from barber.application.availability import Availability
from barber.application.context import ShopContext
from barber.application.ports import BookingFacts, UnitOfWork
from barber.domain.assignment import LeastLoaded
from barber.domain.booking import BookingStatus, Channel
from barber.domain.catalog import Barber
from barber.domain.schedule import total_minutes

MAX_DAYS = 366


@dataclass(frozen=True, slots=True)
class Utilization:
    barber: Barber
    booked_min: int
    working_min: int

    @property
    def percent(self) -> float:
        return round(100 * self.booked_min / self.working_min, 1) if self.working_min else 0.0


@dataclass(frozen=True, slots=True)
class TopService:
    service_id: int
    name: str
    count: int
    revenue: int


@dataclass(frozen=True, slots=True)
class Report:
    date_from: date
    date_to: date
    revenue: int
    previous_revenue: int
    revenue_by_day: list[tuple[date, int]]
    statuses: Counter[str]
    utilization: list[Utilization]
    channels: Counter[Channel]
    top_services: list[TopService]
    new_clients: int
    returning_clients: int

    @property
    def no_show_rate(self) -> float:
        visits = self.statuses[BookingStatus.COMPLETED] + self.statuses[BookingStatus.NO_SHOW]
        return round(self.statuses[BookingStatus.NO_SHOW] / visits, 3) if visits else 0.0


def _revenue(facts: list[BookingFacts]) -> int:
    return sum(f.price for f in facts if f.status == BookingStatus.COMPLETED)


class Stats:
    def __init__(self, uow: UnitOfWork, ctx: ShopContext) -> None:
        self._uow = uow
        self._ctx = ctx

    async def report(self, date_from: date, date_to: date) -> Report:
        date_to = max(date_to, date_from)
        date_from = max(date_from, date_to - timedelta(days=MAX_DAYS))
        span = (date_to - date_from).days + 1
        facts = await self._uow.stats.facts(self._ctx.day_window(date_from, date_to))
        previous = await self._uow.stats.facts(
            self._ctx.day_window(date_from - timedelta(days=span), date_from - timedelta(days=1))
        )
        held = [f for f in facts if f.status != BookingStatus.CANCELLED]
        return Report(
            date_from=date_from,
            date_to=date_to,
            revenue=_revenue(facts),
            previous_revenue=_revenue(previous),
            revenue_by_day=self._by_day(facts, date_from, span),
            statuses=Counter(f.status for f in facts),
            utilization=await self._utilization(held, date_from, span),
            channels=Counter(f.channel for f in held),
            top_services=await self._top_services(held),
            new_clients=len({f.client_id for f in held if f.first_visit}),
            returning_clients=len(
                {f.client_id for f in held if not f.first_visit}
                - {f.client_id for f in held if f.first_visit}
            ),
        )

    def _by_day(self, facts: list[BookingFacts], first: date, span: int) -> list[tuple[date, int]]:
        totals: defaultdict[date, int] = defaultdict(int)
        for f in facts:
            if f.status == BookingStatus.COMPLETED:
                totals[self._ctx.local(f.start).date()] += f.price
        days = [first + timedelta(days=i) for i in range(span)]
        return [(d, totals[d]) for d in days]

    async def _utilization(
        self, held: list[BookingFacts], first: date, span: int
    ) -> list[Utilization]:
        barbers = await self._uow.catalog.barbers()
        days = [first + timedelta(days=i) for i in range(span)]
        plans = await Availability(self._uow, self._ctx, LeastLoaded()).plans(
            [b.id for b in barbers], days
        )
        booked: Counter[int] = Counter()
        for f in held:
            booked[f.barber_id] += f.minutes
        return [
            Utilization(
                barber=b,
                booked_min=booked[b.id],
                working_min=sum(total_minutes(p.working.get(b.id, [])) for p in plans.values()),
            )
            for b in barbers
        ]

    async def _top_services(self, held: list[BookingFacts], limit: int = 5) -> list[TopService]:
        names = {s.id: s.name for s in await self._uow.catalog.services(include_inactive=True)}
        counts = Counter(f.service_id for f in held)
        revenue: Counter[int] = Counter()
        for f in held:
            if f.status == BookingStatus.COMPLETED:
                revenue[f.service_id] += f.price
        return [
            TopService(sid, names.get(sid, "—"), count, revenue[sid])
            for sid, count in counts.most_common(limit)
        ]
