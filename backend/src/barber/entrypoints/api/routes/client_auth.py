from fastapi import APIRouter, Response, status

from barber.application.identity import Identity
from barber.entrypoints.api.deps import (
    CLIENT_COOKIE,
    ClientDep,
    ContainerDep,
    UowDep,
    clear_session,
    set_session,
)
from barber.entrypoints.api.schemas.public import ChallengeOut, ClientOut, ConfirmIn, PhoneIn

router = APIRouter(tags=["client auth"])


@router.post("/auth/phone/request")
async def request_code(body: PhoneIn, container: ContainerDep, uow: UowDep) -> ChallengeOut:
    identity = Identity(uow, container.ctx, container.code_sender)
    challenge, code = await identity.request_code(body.phone)
    await uow.commit()
    shown = code if container.settings.demo_mode else None
    return ChallengeOut(request_id=challenge.id, expires_at=challenge.expires_at, demo_code=shown)


@router.post("/auth/phone/confirm")
async def confirm_code(
    body: ConfirmIn, response: Response, container: ContainerDep, uow: UowDep
) -> ClientOut:
    identity = Identity(uow, container.ctx, container.code_sender)
    try:
        client = await identity.confirm_code(body.request_id, body.code, body.name)
    finally:
        await uow.commit()  # failed attempts are counted even when the code is wrong
    set_session(response, container, CLIENT_COOKIE, client.id)
    return ClientOut.of(client)


@router.get("/me")
async def me(client: ClientDep) -> ClientOut:
    return ClientOut.of(client)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    clear_session(response, CLIENT_COOKIE)
