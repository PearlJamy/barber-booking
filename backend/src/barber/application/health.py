from dataclasses import dataclass
from typing import Protocol


class DatabaseProbe(Protocol):
    async def ping(self) -> bool: ...


@dataclass(frozen=True, slots=True)
class HealthReport:
    database: bool

    @property
    def ok(self) -> bool:
        return self.database


async def check_health(probe: DatabaseProbe) -> HealthReport:
    return HealthReport(database=await probe.ping())
