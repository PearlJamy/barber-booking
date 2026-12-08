from datetime import date

from fastapi import APIRouter

from barber.application.stats import Stats
from barber.domain.staff import Permission
from barber.entrypoints.api.deps import ContainerDep, StaffDep, UowDep
from barber.entrypoints.api.schemas.stats import StatsOut

router = APIRouter(prefix="/admin", tags=["admin stats"])


@router.get("/stats")
async def stats(
    date_from: date, date_to: date, staff: StaffDep, container: ContainerDep, uow: UowDep
) -> StatsOut:
    staff.require(Permission.STATS_READ)
    return StatsOut.of(await Stats(uow, container.ctx).report(date_from, date_to))
