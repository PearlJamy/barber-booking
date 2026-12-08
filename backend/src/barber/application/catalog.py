from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from typing import TypedDict

from barber.application.availability import Availability
from barber.application.context import ShopContext
from barber.application.ports import BarberSchedule, UnitOfWork
from barber.domain.assignment import BarberPicker
from barber.domain.catalog import Barber, BarberLevel, PriceList, Service
from barber.domain.errors import DomainError, NotFoundError
from barber.domain.schedule import ScheduleException, WeeklyShift
from barber.domain.staff import Permission, StaffUser


class BarberChanges(TypedDict, total=False):
    name: str
    level: BarberLevel
    bio: str
    active: bool


class ServiceChanges(TypedDict, total=False):
    name: str
    description: str
    duration_min: int
    base_price: int
    active: bool


@dataclass(frozen=True, slots=True)
class BarberCard:
    barber: Barber
    next_free_at: datetime | None


@dataclass(frozen=True, slots=True)
class PricedService:
    service: Service
    price_from: int
    price_to: int
    price: int | None


class Catalog:
    """Read side of the shop for the site and the bots."""

    def __init__(self, uow: UnitOfWork, ctx: ShopContext, picker: BarberPicker) -> None:
        self._uow = uow
        self._availability = Availability(uow, ctx, picker)

    async def barber_cards(self) -> list[BarberCard]:
        barbers = await self._uow.catalog.barbers()
        services = await self._uow.catalog.services()
        shortest = min((s.duration_min for s in services), default=30)
        next_free = await self._availability.next_free(barbers, shortest)
        return [BarberCard(b, next_free.get(b.id)) for b in barbers]

    async def barber_card(self, slug: str) -> BarberCard:
        cards = [c for c in await self.barber_cards() if c.barber.slug == slug]
        if not cards:
            raise NotFoundError("Мастер не найден")
        return cards[0]

    async def services(self, barber_id: int | None = None) -> list[PricedService]:
        barbers = await self._uow.catalog.barbers()
        prices = await self._uow.catalog.price_list()
        chosen = next((b for b in barbers if b.id == barber_id), None)
        if barber_id is not None and chosen is None:
            raise NotFoundError("Мастер не найден")
        result = []
        for service in await self._uow.catalog.services():
            low, high = prices.price_range(service, barbers)
            exact = prices.price(service, chosen) if chosen else None
            result.append(PricedService(service, low, high, exact))
        return result


class CatalogAdmin:
    """Staff-side management of barbers, services, prices and schedules."""

    def __init__(self, uow: UnitOfWork, staff: StaffUser) -> None:
        self._uow = uow
        self._staff = staff

    async def barbers(self) -> list[Barber]:
        self._staff.require(Permission.BARBERS_READ)
        return await self._uow.catalog.barbers(include_inactive=True)

    async def add_barber(self, barber: Barber) -> Barber:
        self._staff.require(Permission.BARBERS_EDIT)
        if await self._uow.catalog.barber_by_slug(barber.slug):
            raise DomainError("Адрес страницы мастера уже занят")
        return await self._uow.catalog.add_barber(barber)

    async def update_barber(self, barber_id: int, changes: BarberChanges) -> Barber:
        self._staff.require(Permission.BARBERS_EDIT)
        barber = await self._barber(barber_id)
        return await self._uow.catalog.update_barber(replace(barber, **changes))

    async def schedule(self, barber_id: int, today: datetime) -> BarberSchedule:
        self._staff.require_barber_scope(barber_id)
        await self._barber(barber_id)
        day = today.date()
        found = await self._uow.schedules.schedules(
            [barber_id], day, day.replace(year=day.year + 1)
        )
        return found.get(barber_id, BarberSchedule([], []))

    async def replace_weekly(self, barber_id: int, shifts: list[WeeklyShift]) -> None:
        self._staff.require(Permission.SCHEDULE_EDIT)
        await self._barber(barber_id)
        await self._uow.schedules.replace_weekly(barber_id, shifts)

    async def add_exception(self, barber_id: int, exc: ScheduleException) -> ScheduleException:
        self._staff.require(Permission.SCHEDULE_EDIT)
        await self._barber(barber_id)
        return await self._uow.schedules.add_exception(barber_id, exc)

    async def delete_exception(self, barber_id: int, exception_id: int) -> None:
        self._staff.require(Permission.SCHEDULE_EDIT)
        if not await self._uow.schedules.delete_exception(barber_id, exception_id):
            raise NotFoundError("Исключение не найдено")

    async def pricing(self) -> tuple[PriceList, list[Service]]:
        self._staff.require(Permission.PRICING_READ)
        services = await self._uow.catalog.services(include_inactive=True)
        return await self._uow.catalog.price_list(), services

    async def add_service(self, service: Service) -> Service:
        self._staff.require(Permission.PRICING_EDIT)
        return await self._uow.catalog.add_service(service)

    async def update_service(self, service_id: int, changes: ServiceChanges) -> Service:
        self._staff.require(Permission.PRICING_EDIT)
        service = await self._uow.catalog.service(service_id)
        if service is None:
            raise NotFoundError("Услуга не найдена")
        return await self._uow.catalog.update_service(replace(service, **changes))

    async def set_multiplier(self, level: BarberLevel, multiplier: Decimal) -> None:
        self._staff.require(Permission.PRICING_EDIT)
        if not Decimal("0.5") <= multiplier <= Decimal(5):
            raise DomainError("Коэффициент должен быть от 0,5 до 5")
        await self._uow.catalog.set_multiplier(level, multiplier)

    async def set_override(self, barber_id: int, service_id: int, price: int | None) -> None:
        self._staff.require(Permission.PRICING_EDIT)
        await self._barber(barber_id)
        if price is not None and price <= 0:
            raise DomainError("Цена должна быть больше нуля")
        await self._uow.catalog.set_override(barber_id, service_id, price)

    async def _barber(self, barber_id: int) -> Barber:
        barber = await self._uow.catalog.barber(barber_id)
        if barber is None:
            raise NotFoundError("Мастер не найден")
        return barber
