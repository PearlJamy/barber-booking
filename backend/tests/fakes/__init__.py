"""In-memory adapters for the application ports: fast, deterministic use-case tests."""

from types import TracebackType
from typing import Any, Self

from tests.fakes.repos import (
    FakeBookings,
    FakeCatalog,
    FakeChallenges,
    FakeClients,
    FakeOutbox,
    FakeSchedules,
    FakeStaff,
    FakeStats,
)
from tests.fakes.store import NOW, TZ, FixedClock, Store

__all__ = [
    "NOW",
    "TZ",
    "FakeUnitOfWork",
    "FakeUowFactory",
    "FixedClock",
    "MemoryDialogStore",
    "Store",
]


class FakeUnitOfWork:
    """Writes go straight to the shared store; `commit` only counts, as tests need no rollback."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self.catalog = FakeCatalog(store)
        self.schedules = FakeSchedules(store)
        self.bookings = FakeBookings(store)
        self.clients = FakeClients(store)
        self.challenges = FakeChallenges(store)
        self.outbox = FakeOutbox(store)
        self.staff = FakeStaff()
        self.stats = FakeStats()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        del exc_type, exc, tb

    async def commit(self) -> None:
        self.store.commits += 1


class FakeUowFactory:
    def __init__(self, store: Store) -> None:
        self.store = store

    def __call__(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(self.store)


class MemoryDialogStore:
    def __init__(self) -> None:
        self.states: dict[tuple[str, str], dict[str, Any]] = {}

    async def load(self, channel: str, chat_id: str) -> dict[str, Any] | None:
        return self.states.get((channel, chat_id))

    async def save(self, channel: str, chat_id: str, state: dict[str, Any]) -> None:
        self.states[channel, chat_id] = state
