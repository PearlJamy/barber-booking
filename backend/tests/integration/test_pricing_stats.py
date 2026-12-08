import httpx2 as httpx
import pytest

from tests.integration.world import World, at, login_staff

pytestmark = pytest.mark.integration


async def test_pricing_matrix_and_overrides(http: httpx.AsyncClient, world: World) -> None:
    await login_staff(http, "owner")
    pricing = (await http.get("/admin/pricing")).json()
    haircut = next(s for s in pricing["services"] if s["slug"] == "haircut")
    assert haircut["prices"] == {"junior": 1800, "middle": 2350, "top": 2900}
    rate = await http.put("/admin/levels/top", json={"multiplier": 2})
    assert rate.json() == {"level": "top", "multiplier": 2.0}
    assert (await http.put("/admin/levels/top", json={"multiplier": 9})).status_code == 422
    path = f"/admin/barbers/{world.egor}/prices/{world.haircut}"
    assert (await http.put(path, json={"price": 2000})).status_code == 204
    services = (await http.get("/services", params={"barber_id": world.egor})).json()
    assert next(s["price"] for s in services if s["slug"] == "haircut") == 2000
    pricing = (await http.get("/admin/pricing")).json()
    assert pricing["overrides"] == [
        {"barber_id": world.egor, "service_id": world.haircut, "price": 2000}
    ]
    assert (await http.put(path, json={"price": None})).status_code == 204
    assert (await http.get("/admin/pricing")).json()["overrides"] == []


async def test_services_crud(http: httpx.AsyncClient, world: World) -> None:
    await login_staff(http, "owner")
    body = {"name": "Укладка", "slug": "styling", "duration_min": 15, "base_price": 500}
    created = await http.post("/admin/services", json=body)
    assert created.status_code == 201
    assert created.json()["prices"]["top"] == 800
    sid = created.json()["id"]
    patched = await http.patch(f"/admin/services/{sid}", json={"base_price": 600, "active": False})
    assert patched.json()["base_price"] == 600
    assert all(s["slug"] != "styling" for s in (await http.get("/services")).json())
    assert (await http.patch("/admin/services/999", json={"name": "X"})).status_code == 404
    await login_staff(http, "admin")
    assert (
        await http.patch(f"/admin/services/{world.beard}", json={"name": "X"})
    ).status_code == 403
    assert (await http.get("/admin/pricing")).status_code == 200


async def test_stats(http: httpx.AsyncClient, world: World) -> None:
    regular = await world.add_client()
    await world.add_booking(world.artem, at(-10, 12), client_id=regular, status="completed")
    await world.add_booking(
        world.artem, at(-3, 12), client_id=regular, status="completed", channel="telegram"
    )
    await world.add_booking(world.egor, at(-3, 12), status="no_show", price=1000, minutes=30)
    await world.add_booking(world.egor, at(-2, 15), status="cancelled")
    await world.add_booking(world.egor, at(-1, 15), status="completed", channel="vk", price=2000)
    await login_staff(http, "admin")
    stats = (
        await http.get("/admin/stats", params={"date_from": "2026-12-01", "date_to": "2026-12-07"})
    ).json()
    assert stats["revenue"]["total"] == 3800
    assert stats["revenue"]["previous_total"] == 1800
    assert len(stats["revenue"]["by_day"]) == 7
    assert stats["bookings"] == {"total": 4, "completed": 2, "cancelled": 1, "no_show": 1}
    assert stats["no_show_rate"] == pytest.approx(0.333)
    assert stats["clients"] == {"new": 2, "returning": 1}
    assert {c["channel"]: c["count"] for c in stats["channels"]} == {
        "web": 1,
        "telegram": 1,
        "vk": 1,
    }
    artem = next(u for u in stats["utilization"] if u["barber"]["name"] == "Артём")
    assert artem["booked_min"] == 60
    assert artem["working_min"] == 7 * 600
    assert stats["top_services"][0]["name"] == "Стрижка"
