from collections.abc import AsyncIterator, Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import httpx2 as httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from barber.entrypoints.api.app import create_app
from barber.infrastructure.container import Container, build_container
from barber.infrastructure.settings import Settings
from tests.integration.world import NOW, World

PostgresContainer = pytest.importorskip("testcontainers.postgres").PostgresContainer
ALEMBIC_INI = str(Path(__file__).parents[2] / "alembic.ini")


@pytest.fixture(scope="session")
def pg_settings() -> Iterator[Settings]:
    try:
        container = PostgresContainer("postgres:17-alpine", driver="asyncpg").start()
    except Exception as exc:  # noqa: BLE001 - any Docker failure means "skip", not "fail"
        pytest.skip(f"Docker unavailable: {exc}")
    try:
        yield Settings(database_url=container.get_connection_url(), secret_key="test-secret")
    finally:
        container.stop()


@pytest.fixture(scope="session")
def migrated(pg_settings: Settings) -> Settings:
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("BARBER_DATABASE_URL", pg_settings.database_url)
        command.upgrade(Config(ALEMBIC_INI), "head")
    return pg_settings


class FixedClock:
    def __init__(self, now: datetime) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current.astimezone(UTC)


@pytest.fixture
async def container(migrated: Settings) -> AsyncIterator[Container]:
    built = build_container(migrated)
    built.ctx = replace(built.ctx, clock=FixedClock(NOW))
    async with built.engine.begin() as conn:
        tables = await conn.scalar(
            text(
                "SELECT string_agg(quote_ident(tablename), ', ') FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        )
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield built
    await built.close()


@pytest.fixture
async def world(container: Container) -> World:
    return await World.create(container)


@pytest.fixture
async def http(container: Container) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(container.settings, container_factory=lambda _: container)
    app.state.container = container
    app.state.db_probe = container.probe
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api") as client:
        yield client
