from decimal import Decimal

import pytest

from barber.domain.catalog import Barber, BarberLevel, PriceList, Service, round_price

HAIRCUT = Service(1, "haircut", "Стрижка", 60, 1800)
TOP = Barber(1, "artem", "Артём", BarberLevel.TOP)
JUNIOR = Barber(2, "egor", "Егор", BarberLevel.JUNIOR)


@pytest.mark.parametrize(("raw", "rounded"), [("2340", 2350), ("2324", 2300), ("2325", 2350)])
def test_prices_round_to_fifty(raw: str, rounded: int) -> None:
    assert round_price(Decimal(raw)) == rounded


def test_price_is_base_times_level() -> None:
    prices = PriceList()
    assert prices.price(HAIRCUT, JUNIOR) == 1800
    assert prices.price(HAIRCUT, TOP) == 2900


def test_manual_override_wins() -> None:
    prices = PriceList(overrides={(TOP.id, HAIRCUT.id): 3500})
    assert prices.price(HAIRCUT, TOP) == 3500
    assert prices.price(HAIRCUT, JUNIOR) == 1800


def test_price_range_across_barbers() -> None:
    assert PriceList().price_range(HAIRCUT, [TOP, JUNIOR]) == (1800, 2900)
    assert PriceList().price_range(HAIRCUT, []) == (1800, 1800)
