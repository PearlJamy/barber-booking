from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from barber.entrypoints.api import errors
from barber.entrypoints.api.routes import (
    admin_auth,
    admin_catalog,
    admin_journal,
    admin_stats,
    bookings,
    catalog,
    client_auth,
    health,
)
from barber.infrastructure.container import Container, build_container
from barber.infrastructure.settings import Settings, get_settings

ROUTERS = (
    health,
    catalog,
    client_auth,
    bookings,
    admin_auth,
    admin_journal,
    admin_catalog,
    admin_stats,
)


def create_app(
    settings: Settings | None = None,
    container_factory: Callable[[Settings], Container] = build_container,
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = container_factory(settings)
        app.state.container = container
        app.state.db_probe = container.probe
        yield
        await container.close()

    app = FastAPI(title="Barber Booking API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    errors.install(app)
    for module in ROUTERS:
        app.include_router(module.router, prefix="/api")
    return app
