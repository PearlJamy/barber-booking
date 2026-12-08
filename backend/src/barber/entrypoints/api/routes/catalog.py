from datetime import date, time
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from barber.application.availability import Availability, NearestQuery
from barber.application.catalog import Catalog
from barber.entrypoints.api.deps import ContainerDep, UowDep
from barber.entrypoints.api.schemas.public import (
    BarberOut,
    DayOut,
    NearestSlotOut,
    ServiceOut,
    ShopOut,
    SlotOut,
)

router = APIRouter(tags=["catalog"])


@router.get("/shop")
async def shop(container: ContainerDep) -> ShopOut:
    s, policy = container.settings, container.ctx.policy
    return ShopOut(
        name=s.shop_name,
        address=s.shop_address,
        metro=s.shop_metro,
        phone=s.shop_phone,
        timezone=s.timezone,
        opens_at=s.opens_at,
        closes_at=s.closes_at,
        cancel_cutoff_hours=int(policy.change_cutoff.total_seconds() // 3600),
        booking_horizon_days=policy.horizon_days,
    )


@router.get("/barbers")
async def barbers(container: ContainerDep, uow: UowDep) -> list[BarberOut]:
    cards = await Catalog(uow, container.ctx, container.picker).barber_cards()
    return [BarberOut.of(c) for c in cards]


@router.get("/barbers/{slug}")
async def barber(slug: str, container: ContainerDep, uow: UowDep) -> BarberOut:
    return BarberOut.of(await Catalog(uow, container.ctx, container.picker).barber_card(slug))


@router.get("/services")
async def services(
    container: ContainerDep, uow: UowDep, barber_id: int | None = None
) -> list[ServiceOut]:
    items = await Catalog(uow, container.ctx, container.picker).services(barber_id)
    return [ServiceOut.of(i) for i in items]


@router.get("/availability/days")
async def days(
    container: ContainerDep, uow: UowDep, service_id: int, barber_id: int | None = None
) -> list[DayOut]:
    found = await Availability(uow, container.ctx, container.picker).days(service_id, barber_id)
    return [DayOut(date=d, has_slots=has) for d, has in found]


@router.get("/availability/slots")
async def slots(
    container: ContainerDep,
    uow: UowDep,
    service_id: int,
    date: date,
    barber_id: int | None = None,
) -> list[SlotOut]:
    found = await Availability(uow, container.ctx, container.picker).day_slots(
        service_id, date, barber_id
    )
    return [SlotOut.of(s) for s in found]


class NearestIn(BaseModel):
    service_id: int
    date_from: date
    date_to: date
    time_from: time | None = None
    time_to: time | None = None
    barber_id: int | None = None
    limit: int = Field(default=30, ge=1, le=100)


@router.get("/availability/nearest")
async def nearest(
    container: ContainerDep, uow: UowDep, query: Annotated[NearestIn, Query()]
) -> list[NearestSlotOut]:
    found = await Availability(uow, container.ctx, container.picker).nearest(
        NearestQuery(**query.model_dump())
    )
    return [NearestSlotOut.of(s) for s in found]
