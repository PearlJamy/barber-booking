from datetime import datetime

import httpx2 as httpx
import pytest
from sqlalchemy import select

from barber.infrastructure.container import Container
from barber.infrastructure.db import models as m
from barber.infrastructure.db.engine import make_session_factory
from tests.integration.world import World, at, login_client

pytestmark = pytest.mark.integration


async def test_phone_verification(http: httpx.AsyncClient, world: World) -> None:
    assert (await http.get("/me")).status_code == 401
    challenge = (await http.post("/auth/phone/request", json={"phone": "8 999 000 00 01"})).json()
    assert len(challenge["demo_code"]) == 4
    wrong = await http.post(
        "/auth/phone/confirm",
        json={"request_id": challenge["request_id"], "code": "99999", "name": "Иван"},
    )
    assert wrong.json()["code"] == "wrong_code"
    client = await login_client(http, phone="8 999 000 00 01")
    assert client["phone"] == "+79990000001"
    assert (await http.get("/me")).json()["name"] == "Иван"
    await http.post("/auth/logout")
    assert (await http.get("/me")).status_code == 401
    assert world.artem


async def test_code_is_single_use_and_rate_limited(http: httpx.AsyncClient) -> None:
    challenge = (await http.post("/auth/phone/request", json={"phone": "+79990000002"})).json()
    body = {"request_id": challenge["request_id"], "code": challenge["demo_code"], "name": "А"}
    assert (await http.post("/auth/phone/confirm", json=body)).status_code == 200
    reused = await http.post("/auth/phone/confirm", json=body)
    assert reused.json()["code"] == "code_expired"
    for _ in range(2):
        await http.post("/auth/phone/request", json={"phone": "+79990000002"})
    limited = await http.post("/auth/phone/request", json={"phone": "+79990000002"})
    assert limited.status_code == 429
    bad_phone = await http.post("/auth/phone/request", json={"phone": "+1 555 000 0000"})
    assert bad_phone.json()["code"] == "invalid_phone"


async def test_booking_requires_a_session(http: httpx.AsyncClient, world: World) -> None:
    body = {"service_id": world.haircut, "barber_id": world.artem, "start": at(1, 12).isoformat()}
    assert (await http.post("/bookings", json=body)).status_code == 401


async def test_book_specific_barber(
    http: httpx.AsyncClient, world: World, container: Container
) -> None:
    await login_client(http)
    body = {
        "service_id": world.haircut,
        "barber_id": world.artem,
        "start": at(2, 12).isoformat(),
        "comment": "  покороче ",
    }
    created = await http.post("/bookings", json=body)
    assert created.status_code == 201, created.text
    booking = created.json()
    assert booking["start"] == "2026-12-09T12:00:00+03:00"
    assert booking["changeable_until"] == "2026-12-09T10:00:00+03:00"
    assert booking["price"] == 2900
    assert booking["comment"] == "покороче"
    again = await http.post("/bookings", json=body)
    assert again.status_code == 409
    assert again.json()["code"] == "slot_taken"
    async with make_session_factory(container.engine)() as s:
        kinds = (await s.scalars(select(m.OutboxRow.kind).order_by(m.OutboxRow.due_at))).all()
    assert kinds == ["reminder_24h", "reminder_2h"]


@pytest.mark.parametrize(
    ("start", "code"),
    [(at(1, 21), "outside_schedule"), (at(0, 9, 15), "too_late"), (at(20, 12), "too_late")],
)
async def test_booking_rules(
    http: httpx.AsyncClient, world: World, start: datetime, code: str
) -> None:
    await login_client(http)
    body = {"service_id": world.haircut, "barber_id": world.egor, "start": start.isoformat()}
    response = await http.post("/bookings", json=body)
    assert response.status_code == 400
    assert response.json()["code"] == code


async def test_any_barber_goes_to_least_loaded(http: httpx.AsyncClient, world: World) -> None:
    await world.add_booking(world.egor, at(1, 15))
    await login_client(http)
    body = {"service_id": world.haircut, "barber_id": None, "start": at(1, 12).isoformat()}
    first = (await http.post("/bookings", json=body)).json()
    assert first["barber"]["name"] == "Артём"
    second = (await http.post("/bookings", json=body)).json()
    assert second["barber"]["name"] == "Егор"
    third = await http.post("/bookings", json=body)
    assert third.json()["code"] == "no_free_barber"


async def test_any_barber_ties_rotate(http: httpx.AsyncClient, world: World) -> None:
    await login_client(http)

    async def book_any(hour: int) -> str:
        body = {"service_id": world.beard, "barber_id": None, "start": at(3, hour).isoformat()}
        return str((await http.post("/bookings", json=body)).json()["barber"]["name"])

    assert await book_any(12) == "Артём"
    await world.add_booking(world.egor, at(3, 16), minutes=30)
    assert await book_any(14) == "Егор"
    await world.add_booking(world.artem, at(3, 17), minutes=30)
    assert await book_any(15) == "Артём"


async def test_my_bookings_cancel_and_reschedule(http: httpx.AsyncClient, world: World) -> None:
    await login_client(http)
    body = {"service_id": world.haircut, "barber_id": world.egor, "start": at(1, 12).isoformat()}
    booking = (await http.post("/bookings", json=body)).json()
    moved = await http.post(
        f"/me/bookings/{booking['id']}/reschedule",
        json={"start": at(1, 13).isoformat(), "barber_id": world.artem},
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["barber"]["name"] == "Артём"
    assert moved.json()["price"] == 2900
    same_slot = await http.post(
        f"/me/bookings/{booking['id']}/reschedule",
        json={"start": at(1, 13, 30).isoformat(), "barber_id": None},
    )
    assert same_slot.status_code == 200
    ics = await http.get(f"/me/bookings/{booking['id']}/ics")
    assert ics.headers["content-type"].startswith("text/calendar")
    assert "DTSTART:20261208T103000Z" in ics.text
    listed = (await http.get("/me/bookings")).json()
    assert [b["id"] for b in listed] == [booking["id"]]
    cancelled = await http.post(f"/me/bookings/{booking['id']}/cancel")
    assert cancelled.json()["status"] == "cancelled"
    twice = await http.post(f"/me/bookings/{booking['id']}/cancel")
    assert twice.json()["code"] == "invalid_transition"


async def test_change_window_closes_two_hours_before(http: httpx.AsyncClient, world: World) -> None:
    client = await login_client(http)
    soon = await world.add_booking(world.artem, at(0, 10, 30), client_id=int(str(client["id"])))
    response = await http.post(f"/me/bookings/{soon}/cancel")
    assert response.json()["code"] == "change_window_closed"
    foreign = await world.add_booking(world.egor, at(2, 12))
    assert (await http.post(f"/me/bookings/{foreign}/cancel")).status_code == 404
