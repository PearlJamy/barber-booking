from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncEngine

from barber.application.context import ShopContext
from barber.application.ports import CodeSender, PasswordHasher
from barber.domain.assignment import BarberPicker, LeastLoaded
from barber.infrastructure.db.engine import make_engine, make_session_factory
from barber.infrastructure.db.probe import SqlDatabaseProbe
from barber.infrastructure.db.uow import SqlUnitOfWorkFactory
from barber.infrastructure.messaging import DemoCodeSender
from barber.infrastructure.security import ScryptHasher, SessionSigner
from barber.infrastructure.settings import Settings

CLIENT_SESSION_DAYS = 30
STAFF_SESSION_HOURS = 12


@dataclass
class Container:
    """Composition root shared by the API, the bots and the worker."""

    settings: Settings
    engine: AsyncEngine
    uow: SqlUnitOfWorkFactory
    ctx: ShopContext
    probe: SqlDatabaseProbe
    picker: BarberPicker = field(default_factory=LeastLoaded)
    hasher: PasswordHasher = field(default_factory=ScryptHasher)
    code_sender: CodeSender = field(default_factory=DemoCodeSender)

    @property
    def client_sessions(self) -> SessionSigner:
        secret = self.settings.secret_key.get_secret_value()
        return SessionSigner(secret, "client", CLIENT_SESSION_DAYS * 86400)

    @property
    def staff_sessions(self) -> SessionSigner:
        secret = self.settings.secret_key.get_secret_value()
        return SessionSigner(secret, "staff", STAFF_SESSION_HOURS * 3600)

    async def close(self) -> None:
        await self.engine.dispose()


def build_container(settings: Settings) -> Container:
    engine = make_engine(settings.database_url)
    return Container(
        settings=settings,
        engine=engine,
        uow=SqlUnitOfWorkFactory(make_session_factory(engine)),
        ctx=ShopContext(tz=ZoneInfo(settings.timezone)),
        probe=SqlDatabaseProbe(engine),
    )
