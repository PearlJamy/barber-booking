from fastapi import APIRouter, status

from barber.application.catalog import BarberChanges, CatalogAdmin, ServiceChanges
from barber.domain.catalog import Barber, BarberLevel, Service
from barber.domain.schedule import ScheduleException, WeeklyShift
from barber.entrypoints.api.deps import ContainerDep, StaffDep, UowDep
from barber.entrypoints.api.schemas.admin import (
    AdminBarberOut,
    AdminServiceOut,
    BarberIn,
    BarberPatch,
    ExceptionIn,
    ExceptionOut,
    LevelRateIO,
    MultiplierIn,
    OverrideOut,
    PriceIn,
    PricingOut,
    ScheduleOut,
    ServiceIn,
    ServicePatch,
    ShiftIO,
    WeeklyIn,
)

router = APIRouter(prefix="/admin", tags=["admin catalog"])


@router.get("/barbers")
async def barbers(staff: StaffDep, uow: UowDep) -> list[AdminBarberOut]:
    return [AdminBarberOut.of(b) for b in await CatalogAdmin(uow, staff).barbers()]


@router.post("/barbers", status_code=status.HTTP_201_CREATED)
async def add_barber(body: BarberIn, staff: StaffDep, uow: UowDep) -> AdminBarberOut:
    draft = Barber(id=0, slug=body.slug, name=body.name, level=body.level, bio=body.bio)
    barber = await CatalogAdmin(uow, staff).add_barber(draft)
    await uow.commit()
    return AdminBarberOut.of(barber)


@router.patch("/barbers/{barber_id}")
async def update_barber(
    barber_id: int, body: BarberPatch, staff: StaffDep, uow: UowDep
) -> AdminBarberOut:
    changes = BarberChanges(**body.model_dump(exclude_none=True))  # type: ignore[typeddict-item]
    barber = await CatalogAdmin(uow, staff).update_barber(barber_id, changes)
    await uow.commit()
    return AdminBarberOut.of(barber)


async def _schedule(barber_id: int, admin: CatalogAdmin, container: ContainerDep) -> ScheduleOut:
    schedule = await admin.schedule(barber_id, container.ctx.now())
    return ScheduleOut(
        weekly=[ShiftIO(weekday=s.weekday, start=s.start, end=s.end) for s in schedule.weekly],
        exceptions=[ExceptionOut.of(e) for e in schedule.exceptions],
    )


@router.get("/barbers/{barber_id}/schedule")
async def schedule(
    barber_id: int, staff: StaffDep, container: ContainerDep, uow: UowDep
) -> ScheduleOut:
    return await _schedule(barber_id, CatalogAdmin(uow, staff), container)


@router.put("/barbers/{barber_id}/schedule/weekly")
async def replace_weekly(
    barber_id: int, body: WeeklyIn, staff: StaffDep, container: ContainerDep, uow: UowDep
) -> ScheduleOut:
    admin = CatalogAdmin(uow, staff)
    shifts = [WeeklyShift(s.weekday, s.start, s.end) for s in body.weekly]
    await admin.replace_weekly(barber_id, shifts)
    await uow.commit()
    return await _schedule(barber_id, admin, container)


@router.post("/barbers/{barber_id}/schedule/exceptions", status_code=status.HTTP_201_CREATED)
async def add_exception(
    barber_id: int, body: ExceptionIn, staff: StaffDep, uow: UowDep
) -> ExceptionOut:
    exception = ScheduleException(**body.model_dump())
    saved = await CatalogAdmin(uow, staff).add_exception(barber_id, exception)
    await uow.commit()
    return ExceptionOut.of(saved)


@router.delete(
    "/barbers/{barber_id}/schedule/exceptions/{exception_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_exception(barber_id: int, exception_id: int, staff: StaffDep, uow: UowDep) -> None:
    await CatalogAdmin(uow, staff).delete_exception(barber_id, exception_id)
    await uow.commit()


@router.get("/pricing")
async def pricing(staff: StaffDep, uow: UowDep) -> PricingOut:
    prices, services = await CatalogAdmin(uow, staff).pricing()
    return PricingOut(
        levels=[
            LevelRateIO(level=lvl, multiplier=float(m)) for lvl, m in prices.multipliers.items()
        ],
        services=[
            AdminServiceOut.of(s, {lvl: prices.level_price(s, lvl) for lvl in BarberLevel})
            for s in services
        ],
        overrides=[
            OverrideOut(barber_id=b, service_id=s, price=p)
            for (b, s), p in prices.overrides.items()
        ],
    )


async def _service_out(admin: CatalogAdmin, service: Service) -> AdminServiceOut:
    prices, _ = await admin.pricing()
    return AdminServiceOut.of(
        service, {lvl: prices.level_price(service, lvl) for lvl in BarberLevel}
    )


@router.post("/services", status_code=status.HTTP_201_CREATED)
async def add_service(body: ServiceIn, staff: StaffDep, uow: UowDep) -> AdminServiceOut:
    admin = CatalogAdmin(uow, staff)
    service = await admin.add_service(Service(id=0, **body.model_dump()))
    await uow.commit()
    return await _service_out(admin, service)


@router.patch("/services/{service_id}")
async def update_service(
    service_id: int, body: ServicePatch, staff: StaffDep, uow: UowDep
) -> AdminServiceOut:
    admin = CatalogAdmin(uow, staff)
    changes = ServiceChanges(**body.model_dump(exclude_none=True))  # type: ignore[typeddict-item]
    service = await admin.update_service(service_id, changes)
    await uow.commit()
    return await _service_out(admin, service)


@router.put("/levels/{level}")
async def set_multiplier(
    level: BarberLevel, body: MultiplierIn, staff: StaffDep, uow: UowDep
) -> LevelRateIO:
    await CatalogAdmin(uow, staff).set_multiplier(level, body.value)
    await uow.commit()
    return LevelRateIO(level=level, multiplier=float(body.value))


@router.put("/barbers/{barber_id}/prices/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def set_override(
    barber_id: int, service_id: int, body: PriceIn, staff: StaffDep, uow: UowDep
) -> None:
    await CatalogAdmin(uow, staff).set_override(barber_id, service_id, body.price)
    await uow.commit()
