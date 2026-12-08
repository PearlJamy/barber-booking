from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from barber.infrastructure.db.repositories.bookings import SqlBookings
from barber.infrastructure.db.repositories.catalog import SqlCatalog
from barber.infrastructure.db.repositories.clients import SqlChallenges, SqlClients
from barber.infrastructure.db.repositories.outbox import SqlOutbox
from barber.infrastructure.db.repositories.schedule import SqlSchedules
from barber.infrastructure.db.repositories.staff import SqlStaff
from barber.infrastructure.db.repositories.stats import SqlStats


class SqlUnitOfWork:
    """One transaction; rolled back on exit unless `commit()` was called."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = session_factory

    async def __aenter__(self) -> Self:
        self.session = self._factory()
        s = self.session
        self.catalog = SqlCatalog(s)
        self.schedules = SqlSchedules(s)
        self.bookings = SqlBookings(s)
        self.clients = SqlClients(s)
        self.challenges = SqlChallenges(s)
        self.outbox = SqlOutbox(s)
        self.staff = SqlStaff(s)
        self.stats = SqlStats(s)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.session.rollback()
        await self.session.close()

    async def commit(self) -> None:
        await self.session.commit()


class SqlUnitOfWorkFactory:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = session_factory

    def __call__(self) -> SqlUnitOfWork:
        return SqlUnitOfWork(self._factory)
