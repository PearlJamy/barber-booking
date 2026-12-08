from collections.abc import Iterator

import pytest

from barber.infrastructure.settings import Settings

PostgresContainer = pytest.importorskip("testcontainers.postgres").PostgresContainer


@pytest.fixture(scope="session")
def pg_settings() -> Iterator[Settings]:
    try:
        container = PostgresContainer("postgres:17-alpine", driver="asyncpg").start()
    except Exception as exc:  # noqa: BLE001 - any Docker failure means "skip", not "fail"
        pytest.skip(f"Docker unavailable: {exc}")
    try:
        yield Settings(database_url=container.get_connection_url())
    finally:
        container.stop()
