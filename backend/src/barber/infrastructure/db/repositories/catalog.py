from datetime import datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from barber.domain.catalog import DEFAULT_MULTIPLIERS, Barber, BarberLevel, PriceList, Service
from barber.infrastructure.db.models import (
    BarberRow,
    LevelRateRow,
    PriceOverrideRow,
    ServiceRow,
)


def to_barber(row: BarberRow) -> Barber:
    return Barber(
        id=row.id,
        slug=row.slug,
        name=row.name,
        level=BarberLevel(row.level),
        bio=row.bio,
        photo_url=row.photo_url,
        active=row.active,
    )


def to_service(row: ServiceRow) -> Service:
    return Service(
        id=row.id,
        slug=row.slug,
        name=row.name,
        duration_min=row.duration_min,
        base_price=row.base_price,
        description=row.description,
        active=row.active,
    )


class SqlCatalog:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def barbers(self, *, include_inactive: bool = False) -> list[Barber]:
        query = select(BarberRow).order_by(BarberRow.id)
        if not include_inactive:
            query = query.where(BarberRow.active)
        return [to_barber(r) for r in await self._s.scalars(query)]

    async def barber(self, barber_id: int) -> Barber | None:
        row = await self._s.get(BarberRow, barber_id)
        return to_barber(row) if row else None

    async def barber_by_slug(self, slug: str) -> Barber | None:
        row = await self._s.scalar(select(BarberRow).where(BarberRow.slug == slug))
        return to_barber(row) if row else None

    async def add_barber(self, barber: Barber) -> Barber:
        row = BarberRow(
            slug=barber.slug,
            name=barber.name,
            level=barber.level,
            bio=barber.bio,
            photo_url=barber.photo_url,
            active=barber.active,
        )
        self._s.add(row)
        await self._s.flush()
        return to_barber(row)

    async def update_barber(self, barber: Barber) -> Barber:
        row = await self._s.get_one(BarberRow, barber.id)
        row.name, row.level, row.bio = barber.name, barber.level, barber.bio
        row.photo_url, row.active = barber.photo_url, barber.active
        await self._s.flush()
        return to_barber(row)

    async def services(self, *, include_inactive: bool = False) -> list[Service]:
        query = select(ServiceRow).order_by(ServiceRow.id)
        if not include_inactive:
            query = query.where(ServiceRow.active)
        return [to_service(r) for r in await self._s.scalars(query)]

    async def service(self, service_id: int) -> Service | None:
        row = await self._s.get(ServiceRow, service_id)
        return to_service(row) if row else None

    async def add_service(self, service: Service) -> Service:
        row = ServiceRow(
            slug=service.slug,
            name=service.name,
            description=service.description,
            duration_min=service.duration_min,
            base_price=service.base_price,
            active=service.active,
        )
        self._s.add(row)
        await self._s.flush()
        return to_service(row)

    async def update_service(self, service: Service) -> Service:
        row = await self._s.get_one(ServiceRow, service.id)
        row.name, row.description = service.name, service.description
        row.duration_min, row.base_price, row.active = (
            service.duration_min,
            service.base_price,
            service.active,
        )
        await self._s.flush()
        return to_service(row)

    async def price_list(self) -> PriceList:
        multipliers = dict(DEFAULT_MULTIPLIERS)
        for rate in await self._s.scalars(select(LevelRateRow)):
            multipliers[BarberLevel(rate.level)] = rate.multiplier
        overrides = {
            (o.barber_id, o.service_id): o.price
            for o in await self._s.scalars(select(PriceOverrideRow))
        }
        return PriceList(multipliers, overrides)

    async def set_multiplier(self, level: BarberLevel, multiplier: Decimal) -> None:
        stmt = insert(LevelRateRow).values(level=level, multiplier=multiplier)
        await self._s.execute(
            stmt.on_conflict_do_update(index_elements=["level"], set_={"multiplier": multiplier})
        )

    async def set_override(self, barber_id: int, service_id: int, price: int | None) -> None:
        if price is None:
            await self._s.execute(
                delete(PriceOverrideRow).where(
                    PriceOverrideRow.barber_id == barber_id,
                    PriceOverrideRow.service_id == service_id,
                )
            )
            return
        stmt = insert(PriceOverrideRow).values(
            barber_id=barber_id, service_id=service_id, price=price
        )
        await self._s.execute(
            stmt.on_conflict_do_update(
                index_elements=["barber_id", "service_id"], set_={"price": price}
            )
        )

    async def mark_auto_assigned(self, barber_id: int, at: datetime) -> None:
        row = await self._s.get_one(BarberRow, barber_id)
        row.last_auto_assigned_at = at
        await self._s.flush()

    async def last_auto_assigned(self) -> dict[int, datetime]:
        rows = await self._s.execute(
            select(BarberRow.id, BarberRow.last_auto_assigned_at).where(
                BarberRow.last_auto_assigned_at.is_not(None)
            )
        )
        return {barber_id: at for barber_id, at in rows.tuples() if at is not None}
