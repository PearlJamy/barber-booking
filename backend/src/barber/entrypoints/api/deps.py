from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request, Response

from barber.application.context import ShopContext
from barber.application.ports import UnitOfWork
from barber.domain.clients import Client
from barber.domain.errors import NotAuthenticatedError
from barber.domain.staff import StaffUser
from barber.infrastructure.container import Container
from barber.infrastructure.security import SessionSigner

CLIENT_COOKIE = "client_session"
STAFF_COOKIE = "staff_session"


def get_container(request: Request) -> Container:
    container: Container = request.app.state.container
    return container


ContainerDep = Annotated[Container, Depends(get_container)]


def get_ctx(container: ContainerDep) -> ShopContext:
    return container.ctx


async def get_uow(container: ContainerDep) -> AsyncIterator[UnitOfWork]:
    async with container.uow() as uow:
        yield uow


CtxDep = Annotated[ShopContext, Depends(get_ctx)]
UowDep = Annotated[UnitOfWork, Depends(get_uow)]


def set_session(response: Response, container: Container, name: str, subject: int) -> None:
    signer = container.client_sessions if name == CLIENT_COOKIE else container.staff_sessions
    response.set_cookie(
        name,
        signer.sign(subject),
        max_age=signer.max_age,
        httponly=True,
        samesite="lax",
        secure=container.settings.secure_cookies,
        path="/api",
    )


def clear_session(response: Response, name: str) -> None:
    response.delete_cookie(name, path="/api")


def _subject(request: Request, name: str, signer: SessionSigner) -> int:
    subject = signer.read(request.cookies.get(name))
    if subject is None:
        raise NotAuthenticatedError
    return subject


async def current_client(request: Request, container: ContainerDep, uow: UowDep) -> Client:
    client = await uow.clients.get(_subject(request, CLIENT_COOKIE, container.client_sessions))
    if client is None:
        raise NotAuthenticatedError
    return client


async def current_staff(request: Request, container: ContainerDep, uow: UowDep) -> StaffUser:
    user = await uow.staff.get(_subject(request, STAFF_COOKIE, container.staff_sessions))
    if user is None:
        raise NotAuthenticatedError
    return user


ClientDep = Annotated[Client, Depends(current_client)]
StaffDep = Annotated[StaffUser, Depends(current_staff)]
