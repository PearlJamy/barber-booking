import pytest
from sqlalchemy import text

from barber.infrastructure.db.engine import make_engine
from barber.infrastructure.db.probe import SqlDatabaseProbe
from barber.infrastructure.settings import Settings

pytestmark = pytest.mark.integration


async def test_probe_reaches_postgres(pg_settings: Settings) -> None:
    engine = make_engine(pg_settings.database_url)
    try:
        assert await SqlDatabaseProbe(engine).ping()
    finally:
        await engine.dispose()


async def test_migrations_reach_head(migrated: Settings) -> None:
    engine = make_engine(migrated.database_url)
    try:
        async with engine.connect() as conn:
            version = await conn.scalar(text("SELECT version_num FROM alembic_version"))
            constraint = await conn.scalar(
                text("SELECT conname FROM pg_constraint WHERE conname = 'bookings_no_overlap'")
            )
        assert version == "0002"
        assert constraint == "bookings_no_overlap"
    finally:
        await engine.dispose()
