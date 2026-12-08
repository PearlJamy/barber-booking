import asyncio
from datetime import timedelta

import httpx2 as httpx
import pytest
from sqlalchemy.exc import IntegrityError

from barber.infrastructure.container import Container
from barber.infrastructure.db import models as m
from barber.infrastructure.db.engine import make_session_factory
from tests.integration.world import World, at, login_client

pytestmark = pytest.mark.integration
PARALLEL = 10


async def test_parallel_requests_for_one_slot_yield_one_booking(
    http: httpx.AsyncClient, world: World
) -> None:
    await login_client(http)
    body = {"service_id": world.haircut, "barber_id": world.artem, "start": at(1, 12).isoformat()}
    responses = await asyncio.gather(*(http.post("/bookings", json=body) for _ in range(PARALLEL)))
    codes = sorted(r.status_code for r in responses)
    assert codes == [201] + [409] * (PARALLEL - 1)
    assert {r.json()["code"] for r in responses if r.status_code == 409} == {"slot_taken"}


async def test_parallel_any_barber_requests_fill_each_barber_once(
    http: httpx.AsyncClient, world: World
) -> None:
    await login_client(http)
    body = {"service_id": world.haircut, "barber_id": None, "start": at(1, 12).isoformat()}
    responses = await asyncio.gather(*(http.post("/bookings", json=body) for _ in range(PARALLEL)))
    booked = [r.json()["barber"]["id"] for r in responses if r.status_code == 201]
    assert sorted(booked) == sorted([world.artem, world.egor])
    assert {r.json()["code"] for r in responses if r.status_code != 201} <= {
        "slot_taken",
        "no_free_barber",
    }


async def _insert(container: Container, world: World, client_id: int, minutes: int) -> bool:
    start = at(2, 12) + timedelta(minutes=minutes)
    async with make_session_factory(container.engine)() as s:
        s.add(
            m.BookingRow(
                barber_id=world.egor,
                service_id=world.haircut,
                client_id=client_id,
                starts_at=start,
                ends_at=start + timedelta(hours=1),
                price=1800,
                channel="web",
                status="confirmed",
            )
        )
        try:
            await s.commit()
        except IntegrityError:
            return False
        return True


async def test_database_rejects_overlaps_without_the_application(
    container: Container, world: World
) -> None:
    client_id = await world.add_client()
    results = await asyncio.gather(
        *(_insert(container, world, client_id, minute) for minute in (0, 15, 30, 45, 0, 15))
    )
    assert results.count(True) == 1
    assert await _insert(container, world, client_id, 60)


async def test_cancelled_bookings_free_the_slot(container: Container, world: World) -> None:
    await world.add_booking(world.artem, at(3, 12), status="cancelled")
    await world.add_booking(world.artem, at(3, 12))
    with pytest.raises(IntegrityError):
        await world.add_booking(world.artem, at(3, 12, 30))
    assert container
