from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

PRICE_STEP = 50


class BarberLevel(StrEnum):
    JUNIOR = "junior"
    MIDDLE = "middle"
    TOP = "top"


@dataclass(frozen=True, slots=True)
class Barber:
    id: int
    slug: str
    name: str
    level: BarberLevel
    bio: str = ""
    photo_url: str | None = None
    active: bool = True


@dataclass(frozen=True, slots=True)
class Service:
    id: int
    slug: str
    name: str
    duration_min: int
    base_price: int
    description: str = ""
    active: bool = True


DEFAULT_MULTIPLIERS: Mapping[BarberLevel, Decimal] = {
    BarberLevel.JUNIOR: Decimal("1.0"),
    BarberLevel.MIDDLE: Decimal("1.3"),
    BarberLevel.TOP: Decimal("1.6"),
}


def round_price(value: Decimal) -> int:
    steps = (value / PRICE_STEP).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return int(steps) * PRICE_STEP


@dataclass(frozen=True, slots=True)
class PriceList:
    """Price = base price × level multiplier, unless the barber has a manual override."""

    multipliers: Mapping[BarberLevel, Decimal] = field(
        default_factory=lambda: dict(DEFAULT_MULTIPLIERS)
    )
    overrides: Mapping[tuple[int, int], int] = field(default_factory=dict)

    def level_price(self, service: Service, level: BarberLevel) -> int:
        return round_price(service.base_price * self.multipliers[level])

    def price(self, service: Service, barber: Barber) -> int:
        override = self.overrides.get((barber.id, service.id))
        return override if override is not None else self.level_price(service, barber.level)

    def price_range(self, service: Service, barbers: list[Barber]) -> tuple[int, int]:
        prices = [self.price(service, b) for b in barbers] or [service.base_price]
        return min(prices), max(prices)
