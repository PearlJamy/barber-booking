from fastapi import APIRouter, Response, status

from barber.application.staff import StaffAuth
from barber.entrypoints.api.deps import (
    STAFF_COOKIE,
    ContainerDep,
    StaffDep,
    UowDep,
    clear_session,
    set_session,
)
from barber.entrypoints.api.schemas.admin import DemoAccountOut, LoginIn, StaffUserOut
from barber.infrastructure.demo import DEMO_ACCOUNTS

router = APIRouter(prefix="/admin/auth", tags=["admin auth"])


@router.get("/demo-accounts")
async def demo_accounts(container: ContainerDep) -> list[DemoAccountOut]:
    if not container.settings.demo_mode:
        return []
    return [
        DemoAccountOut(login=a.login, password=a.password, role=a.role, name=a.name)
        for a in DEMO_ACCOUNTS
    ]


@router.post("/login")
async def login(
    body: LoginIn, response: Response, container: ContainerDep, uow: UowDep
) -> StaffUserOut:
    user = await StaffAuth(uow, container.hasher).login(body.login, body.password)
    set_session(response, container, STAFF_COOKIE, user.id)
    return StaffUserOut.of(user)


@router.get("/me")
async def me(user: StaffDep) -> StaffUserOut:
    return StaffUserOut.of(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    clear_session(response, STAFF_COOKIE)
