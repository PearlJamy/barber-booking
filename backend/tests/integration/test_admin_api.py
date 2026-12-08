import httpx2 as httpx
import pytest

from tests.integration.world import World, at, login_staff

pytestmark = pytest.mark.integration


async def test_login_and_demo_accounts(http: httpx.AsyncClient, world: World) -> None:
    demo = (await http.get("/admin/auth/demo-accounts")).json()
    assert [a["login"] for a in demo] == ["owner", "admin", "artem"]
    bad = await http.post("/admin/auth/login", json={"login": "owner", "password": "nope"})
    assert bad.status_code == 401
    unknown = await http.post("/admin/auth/login", json={"login": "ghost", "password": "x"})
    assert unknown.json()["code"] == "bad_credentials"
    assert (await http.get("/admin/auth/me")).status_code == 401
    await login_staff(http, "artem")
    me = (await http.get("/admin/auth/me")).json()
    assert me == {
        "id": 3,
        "login": "artem",
        "name": "Артём",
        "role": "barber",
        "barber_id": world.artem,
    }
    await http.post("/admin/auth/logout")
    assert (await http.get("/admin/auth/me")).status_code == 401


async def test_journal_scope_by_role(http: httpx.AsyncClient, world: World) -> None:
    await world.add_booking(world.artem, at(0, 12))
    await world.add_booking(world.egor, at(0, 13))
    await login_staff(http, "admin")
    full = (await http.get("/admin/journal", params={"date": "2026-12-07"})).json()
    assert [b["name"] for b in full["barbers"]] == ["Артём", "Егор"]
    assert len(full["bookings"]) == 2
    assert full["working"][0]["intervals"][0]["start"] == "2026-12-07T10:00:00+03:00"
    await login_staff(http, "artem")
    own = (await http.get("/admin/journal", params={"date": "2026-12-07"})).json()
    assert [b["barber_id"] for b in own["bookings"]] == [world.artem]
    assert (
        await http.get("/admin/stats", params={"date_from": "2026-12-01", "date_to": "2026-12-07"})
    ).status_code == 403


async def test_visit_outcomes(http: httpx.AsyncClient, world: World) -> None:
    mine = await world.add_booking(world.artem, at(-1, 12))
    other = await world.add_booking(world.egor, at(-1, 12))
    future = await world.add_booking(world.artem, at(1, 12))
    await login_staff(http, "artem")
    done = await http.post(f"/admin/bookings/{mine}/status", json={"status": "no_show"})
    assert done.json()["status"] == "no_show"
    assert (
        await http.post(f"/admin/bookings/{other}/status", json={"status": "completed"})
    ).status_code == 403
    cancel = await http.post(f"/admin/bookings/{future}/status", json={"status": "cancelled"})
    assert cancel.status_code == 403
    early = await http.post(f"/admin/bookings/{future}/status", json={"status": "completed"})
    assert early.json()["code"] == "invalid_transition"
    await login_staff(http, "admin")
    assert (
        await http.post(f"/admin/bookings/{future}/status", json={"status": "cancelled"})
    ).json()["status"] == "cancelled"
    assert (
        await http.post("/admin/bookings/999/status", json={"status": "completed"})
    ).status_code == 404


async def test_front_desk_booking(http: httpx.AsyncClient, world: World) -> None:
    await login_staff(http, "admin")
    body = {
        "service_id": world.beard,
        "barber_id": world.egor,
        "start": at(1, 15).isoformat(),
        "client_name": "Олег",
        "client_phone": "+7 916 000-00-00",
    }
    created = await http.post("/admin/bookings", json=body)
    assert created.status_code == 201, created.text
    assert created.json()["channel"] == "admin"
    assert created.json()["client"]["phone"] == "+79160000000"
    await login_staff(http, "artem")
    assert (await http.post("/admin/bookings", json=body)).status_code == 403


async def test_barbers_and_schedule(http: httpx.AsyncClient, world: World) -> None:
    await login_staff(http, "owner")
    new = await http.post(
        "/admin/barbers", json={"name": "Олег", "slug": "oleg", "level": "middle"}
    )
    assert new.status_code == 201
    dup = await http.post(
        "/admin/barbers", json={"name": "Олег", "slug": "oleg", "level": "middle"}
    )
    assert dup.status_code == 400
    oleg = new.json()["id"]
    patched = await http.patch(f"/admin/barbers/{oleg}", json={"level": "top", "active": False})
    assert patched.json()["level"] == "top"
    assert len((await http.get("/admin/barbers")).json()) == 3
    assert len((await http.get("/barbers")).json()) == 2
    weekly = {"weekly": [{"weekday": 0, "start": "10:00", "end": "14:00"}]}
    schedule = (await http.put(f"/admin/barbers/{world.egor}/schedule/weekly", json=weekly)).json()
    assert schedule["weekly"] == [{"weekday": 0, "start": "10:00", "end": "14:00"}]
    vacation = {
        "kind": "vacation",
        "date_from": "2026-12-10",
        "date_to": "2026-12-12",
        "note": "Отпуск",
    }
    added = await http.post(f"/admin/barbers/{world.egor}/schedule/exceptions", json=vacation)
    assert added.status_code == 201
    lunch = {
        "kind": "break",
        "date_from": "2026-12-08",
        "date_to": "2026-12-08",
        "start_time": "13:00",
        "end_time": "14:00",
    }
    timed = await http.post(f"/admin/barbers/{world.egor}/schedule/exceptions", json=lunch)
    assert timed.status_code == 201, timed.text
    assert timed.json()["start_time"] == "13:00"
    broken = {"kind": "break", "date_from": "2026-12-10", "date_to": "2026-12-10"}
    invalid = await http.post(f"/admin/barbers/{world.egor}/schedule/exceptions", json=broken)
    assert invalid.json()["code"] == "invalid_schedule"
    listed = (await http.get(f"/admin/barbers/{world.egor}/schedule")).json()
    assert [e["kind"] for e in listed["exceptions"]] == ["break", "vacation"]
    path = f"/admin/barbers/{world.egor}/schedule/exceptions/{added.json()['id']}"
    assert (await http.delete(path)).status_code == 204
    assert (await http.delete(path)).status_code == 404
    assert (await http.get("/admin/barbers/999/schedule")).status_code == 404


async def test_barber_permissions(http: httpx.AsyncClient, world: World) -> None:
    await login_staff(http, "admin")
    assert (
        await http.post("/admin/barbers", json={"name": "X", "slug": "xx", "level": "junior"})
    ).status_code == 403
    await login_staff(http, "artem")
    assert (await http.get(f"/admin/barbers/{world.artem}/schedule")).status_code == 200
    assert (await http.get(f"/admin/barbers/{world.egor}/schedule")).status_code == 403
    assert (await http.get("/admin/barbers")).status_code == 403
