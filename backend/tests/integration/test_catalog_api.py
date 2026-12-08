import httpx2 as httpx
import pytest

from tests.integration.world import World, at

pytestmark = pytest.mark.integration


async def test_shop(http: httpx.AsyncClient) -> None:
    body = (await http.get("/shop")).json()
    assert body["cancel_cutoff_hours"] == 2
    assert body["booking_horizon_days"] == 14


async def test_barbers_show_next_free_slot(http: httpx.AsyncClient, world: World) -> None:
    await world.add_booking(world.artem, at(0, 10))
    barbers = {b["slug"]: b for b in (await http.get("/barbers")).json()}
    assert barbers["artem"]["next_free_at"] == "2026-12-07T11:00:00+03:00"
    assert barbers["egor"]["next_free_at"] == "2026-12-07T10:00:00+03:00"
    assert (await http.get("/barbers/egor")).json()["level"] == "junior"
    missing = await http.get("/barbers/nobody")
    assert missing.status_code == 404
    assert missing.json()["code"] == "not_found"


async def test_services_with_level_prices(http: httpx.AsyncClient, world: World) -> None:
    services = {s["slug"]: s for s in (await http.get("/services")).json()}
    assert services["haircut"]["price_from"] == 1800
    assert services["haircut"]["price_to"] == 2900
    assert services["haircut"]["price"] is None
    for_artem = (await http.get("/services", params={"barber_id": world.artem})).json()
    assert {s["slug"]: s["price"] for s in for_artem} == {"haircut": 2900, "beard": 1600}
    assert (await http.get("/services", params={"barber_id": 999})).status_code == 404


async def test_days_cover_the_horizon(http: httpx.AsyncClient, world: World) -> None:
    days = (await http.get("/availability/days", params={"service_id": world.haircut})).json()
    assert len(days) == 14
    assert days[0] == {"date": "2026-12-07", "has_slots": True}


async def test_slots_specific_and_any_barber(http: httpx.AsyncClient, world: World) -> None:
    await world.add_booking(world.artem, at(1, 10))
    params: dict[str, str | int] = {"service_id": world.haircut, "date": "2026-12-08"}
    own = (
        await http.get("/availability/slots", params={**params, "barber_id": world.artem})
    ).json()
    assert own[0]["start"] == "2026-12-08T11:00:00+03:00"
    assert own[0]["barber_ids"] == [world.artem]
    union = (await http.get("/availability/slots", params=params)).json()
    assert union[0] == {
        "start": "2026-12-08T10:00:00+03:00",
        "end": "2026-12-08T11:00:00+03:00",
        "barber_ids": [world.egor],
    }
    assert union[4]["barber_ids"] == [world.artem, world.egor]
    outside = await http.get("/availability/slots", params={**params, "date": "2027-02-01"})
    assert outside.json() == []


async def test_today_hides_past_and_short_notice(http: httpx.AsyncClient, world: World) -> None:
    params: dict[str, str | int] = {
        "service_id": world.beard,
        "date": "2026-12-07",
        "barber_id": world.egor,
    }
    slots = (await http.get("/availability/slots", params=params)).json()
    assert slots[0]["start"] == "2026-12-07T10:00:00+03:00"
    assert slots[-1]["start"] == "2026-12-07T19:30:00+03:00"


async def test_nearest_in_range(http: httpx.AsyncClient, world: World) -> None:
    await world.add_booking(world.egor, at(1, 17))
    params: dict[str, str | int] = {
        "service_id": world.haircut,
        "date_from": "2026-12-08",
        "date_to": "2026-12-09",
        "time_from": "17:00",
        "time_to": "19:00",
        "limit": 3,
    }
    found = (await http.get("/availability/nearest", params=params)).json()
    assert [(s["start"][11:16], s["barber"]["name"], s["price"]) for s in found] == [
        ("17:00", "Артём", 2900),
        ("17:15", "Артём", 2900),
        ("17:30", "Артём", 2900),
    ]
    late = (await http.get("/availability/nearest", params={**params, "time_from": "18:30"})).json()
    assert late == []
    bad = await http.get("/availability/nearest", params={**params, "limit": 0})
    assert bad.status_code == 422
    assert bad.json()["code"] == "validation_error"
