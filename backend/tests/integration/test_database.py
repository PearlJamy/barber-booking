from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from barber.infrastructure.db.engine import make_engine
from barber.infrastructure.db.probe import SqlDatabaseProbe
from barber.infrastructure.settings import Settings

pytestmark = pytest.mark.integration
ALEMBIC_INI = str(Path(__file__).parents[2] / "alembic.ini")


async def test_probe_reaches_postgres(pg_settings: Settings) -> None:
    engine = make_engine(pg_settings.database_url)
    try:
        assert await SqlDatabaseProbe(engine).ping()
    finally:
        await engine.dispose()


def test_migrations_apply(pg_settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BARBER_DATABASE_URL", pg_settings.database_url)
    command.upgrade(Config(ALEMBIC_INI), "head")


async def test_migration_head_recorded(pg_settings: Settings) -> None:
    engine = make_engine(pg_settings.database_url)
    try:
        async with engine.connect() as conn:
            version = await conn.scalar(text("SELECT version_num FROM alembic_version"))
        assert version == "0001"
    finally:
        await engine.dispose()
