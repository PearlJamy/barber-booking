"""Demo data: barbers, services, schedules, staff and two months of booking history."""

import random
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from barber.domain.booking import BookingStatus, Channel
from barber.domain.catalog import Barber, BarberLevel, PriceList, Service
from barber.domain.schedule import ExceptionKind
from barber.infrastructure.db import models as m
from barber.infrastructure.demo import DEMO_ACCOUNTS
from barber.infrastructure.security import ScryptHasher
from barber.infrastructure.seed_data import (
    BARBERS,
    COMMENTS,
    FIRST_NAMES,
    LAST_NAMES,
    SERVICES,
    WEEKLY,
)

HISTORY_DAYS = 62
FUTURE_DAYS = 14
CHANNELS = (Channel.WEB, Channel.TELEGRAM, Channel.VK, Channel.ADMIN, Channel.MAX)
CHANNEL_WEIGHTS = (40, 30, 15, 10, 5)
SERVICE_WEIGHTS = (30, 18, 16, 12, 6, 8, 5)  # in SERVICES order
TABLES = (
    m.OutboxRow, m.BookingRow, m.ClientAccountRow, m.ClientRow, m.PhoneChallengeRow,
    m.StaffUserRow, m.PriceOverrideRow, m.LevelRateRow, m.ScheduleExceptionRow,
    m.WeeklyShiftRow, m.DialogSessionRow, m.ServiceRow, m.BarberRow,
)  # fmt: skip


@dataclass
class SeedPlan:
    today: date
    tz: ZoneInfo
    rng: random.Random = field(default_factory=lambda: random.Random(20261208))  # noqa: S311


async def is_seeded(session: AsyncSession) -> bool:
    return bool(await session.scalar(select(func.count()).select_from(m.BarberRow)))


async def reset(session: AsyncSession) -> None:
    for table in TABLES:
        await session.execute(delete(table))


async def seed(session: AsyncSession, today: date, tz: ZoneInfo) -> None:
    plan = SeedPlan(today, tz)
    barbers = await _catalog(session)
    await _schedules(session, plan, barbers)
    await _staff(session, barbers)
    services = [
        Service(r.id, r.slug, r.name, r.duration_min, r.base_price)
        for r in await session.scalars(select(m.ServiceRow).order_by(m.ServiceRow.id))
    ]
    await _bookings(session, plan, barbers, services)
    await session.commit()


async def _catalog(session: AsyncSession) -> list[Barber]:
    rows = [m.BarberRow(slug=s, name=n, level=lvl, bio=b) for s, n, lvl, b in BARBERS]
    session.add_all(rows)
    session.add_all(
        m.ServiceRow(slug=s, name=n, duration_min=d, base_price=p, description=t)
        for s, n, d, p, t in SERVICES
    )
    await session.flush()
    ildar = next(r.id for r in rows if r.slug == "ildar")
    shave = await session.scalar(select(m.ServiceRow.id).where(m.ServiceRow.slug == "shave"))
    session.add(m.PriceOverrideRow(barber_id=ildar, service_id=shave, price=2200))
    return [Barber(r.id, r.slug, r.name, BarberLevel(r.level)) for r in rows]


async def _schedules(session: AsyncSession, plan: SeedPlan, barbers: list[Barber]) -> None:
    for barber in barbers:
        weekdays, shifts = WEEKLY[barber.slug]
        session.add_all(
            m.WeeklyShiftRow(barber_id=barber.id, weekday=d, start_time=s, end_time=e)
            for d in weekdays
            for s, e in shifts
        )
    by_slug = {b.slug: b.id for b in barbers}
    session.add_all(
        [
            m.ScheduleExceptionRow(
                barber_id=by_slug["egor"],
                kind=ExceptionKind.VACATION,
                date_from=plan.today + timedelta(days=8),
                date_to=plan.today + timedelta(days=12),
                note="Отпуск",
            ),
            m.ScheduleExceptionRow(
                barber_id=by_slug["artem"],
                kind=ExceptionKind.BREAK,
                date_from=plan.today + timedelta(days=2),
                date_to=plan.today + timedelta(days=2),
                start_time=time(17),
                end_time=time(18),
                note="Обучение",
            ),
            m.ScheduleExceptionRow(
                barber_id=by_slug["alina"],
                kind=ExceptionKind.DAY_OFF,
                date_from=plan.today + timedelta(days=4),
                date_to=plan.today + timedelta(days=4),
                note="Отгул",
            ),
        ]
    )
    await session.flush()


async def _staff(session: AsyncSession, barbers: list[Barber]) -> None:
    hasher = ScryptHasher()
    by_slug = {b.slug: b.id for b in barbers}
    session.add_all(
        m.StaffUserRow(
            login=a.login,
            name=a.name,
            password_hash=hasher.hash(a.password),
            role=a.role,
            barber_id=by_slug.get(a.barber_slug) if a.barber_slug else None,
        )
        for a in DEMO_ACCOUNTS
    )
    await session.flush()


async def _clients(session: AsyncSession, plan: SeedPlan, count: int) -> list[int]:
    rows = [
        m.ClientRow(
            name=f"{plan.rng.choice(FIRST_NAMES)} {plan.rng.choice(LAST_NAMES)}",
            phone=f"+79{plan.rng.randrange(10**9):09d}",
        )
        for _ in range(count)
    ]
    session.add_all(rows)
    await session.flush()
    return [r.id for r in rows]


def _status(plan: SeedPlan, start: datetime, now: datetime) -> BookingStatus:
    roll = plan.rng.random()
    if roll < 0.08:  # noqa: PLR2004
        return BookingStatus.CANCELLED
    if start >= now:
        return BookingStatus.CONFIRMED
    return BookingStatus.NO_SHOW if roll < 0.14 else BookingStatus.COMPLETED  # noqa: PLR2004


@dataclass
class BookingFactory:
    plan: SeedPlan
    services: list[Service]
    client_ids: list[int]
    now: datetime
    prices: PriceList = field(default_factory=PriceList)

    def client(self) -> int:
        regulars = self.client_ids[:50]
        return self.plan.rng.choice(regulars if self.plan.rng.random() < 0.6 else self.client_ids)  # noqa: PLR2004

    def fill(
        self, barber: Barber, start: datetime, end: datetime, load: float
    ) -> list[m.BookingRow]:
        rng, rows, cursor = self.plan.rng, [], start
        while cursor < end:
            service = rng.choices(self.services, SERVICE_WEIGHTS[: len(self.services)])[0]
            finish = cursor + timedelta(minutes=service.duration_min)
            if finish > end:
                break
            if rng.random() >= load:
                cursor += timedelta(minutes=rng.choice((15, 30, 60)))
                continue
            rows.append(
                m.BookingRow(
                    barber_id=barber.id,
                    service_id=service.id,
                    client_id=self.client(),
                    starts_at=cursor,
                    ends_at=finish,
                    price=self.prices.price(service, barber),
                    channel=rng.choices(CHANNELS, CHANNEL_WEIGHTS)[0],
                    status=_status(self.plan, cursor, self.now),
                    comment=rng.choice(COMMENTS),
                    created_at=cursor - timedelta(days=rng.randint(1, 10)),
                )
            )
            cursor = finish
        return rows


async def _bookings(
    session: AsyncSession, plan: SeedPlan, barbers: list[Barber], services: list[Service]
) -> None:
    factory = BookingFactory(
        plan, services, await _clients(session, plan, 160), datetime.now(plan.tz)
    )
    for offset in range(-HISTORY_DAYS, FUTURE_DAYS):
        day = plan.today + timedelta(days=offset)
        load = 0.75 if offset < 0 else max(0.15, 0.6 - offset * 0.04)
        for barber in barbers:
            weekdays, shifts = WEEKLY[barber.slug]
            if day.weekday() not in weekdays:
                continue
            for shift_start, shift_end in shifts:
                start = datetime.combine(day, shift_start, tzinfo=plan.tz)
                end = datetime.combine(day, shift_end, tzinfo=plan.tz)
                session.add_all(factory.fill(barber, start, end, load))
        await session.flush()
