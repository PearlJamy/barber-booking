from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel

from barber.application.health import DatabaseProbe, check_health

router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    status: str
    database: bool


def get_db_probe(request: Request) -> DatabaseProbe:
    probe: DatabaseProbe = request.app.state.db_probe
    return probe


@router.get("/health")
async def health(
    response: Response,
    probe: Annotated[DatabaseProbe, Depends(get_db_probe)],
) -> HealthOut:
    report = await check_health(probe)
    if not report.ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthOut(status="ok" if report.ok else "degraded", database=report.database)
