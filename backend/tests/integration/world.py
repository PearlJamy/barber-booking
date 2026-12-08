import itertools
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx2 as httpx

from barber.infrastructure.container import Container
from barber.infrastructure.db import models as m
from barber.infrastructure.db.engine import make_session_factory
from barber.infrastructure.security import ScryptHasher

TZ = ZoneInfo("Europe/Moscow")
NOW = datetime(2026, 12, 7, 9, 0, tzinfo=TZ)  # Monday
PASSWORD = "pass"
_phones = itertools.count(1)


def at(days: int, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(NOW.date() + timedelta(days=days), time(hour, minute), tzinfo=TZ)


@dataclass
class World:
    """Two barbers working 10–20 every day, two services, three staff accounts."""

    container: Container
    artem: int = 0
    egor: int = 0
    haircut: int = 0
    beard: int = 0

    @classmethod
    async def create(cls, container: Container) -> "World":
        world = cls(container)
        async with make_session_factory(container.engine)() as s:
            artem = m.BarberRow(slug="artem", name="Артём", level="top", bio="")
            egor = m.BarberRow(slug="egor", name="Егор", level="junior", bio="")
            haircut = m.ServiceRow(slug="haircut", name="Стрижка", duration_min=60, base_price=1800)
            beard = m.ServiceRow(slug="beard", name="Борода", duration_min=30, base_price=1000)
            s.add_all([artem, egor, haircut, beard])
            await s.flush()
            s.add_all(
                m.WeeklyShiftRow(barber_id=b.id, weekday=d, start_time=time(10), end_time=time(20))
                for b in (artem, egor)
                for d in range(7)
            )
            hashed = ScryptHasher().hash(PASSWORD)
            s.add_all(
                [
                    m.StaffUserRow(
                        login="owner", name="Владелец", password_hash=hashed, role="owner"
                    ),
                    m.StaffUserRow(login="admin", name="Админ", password_hash=hashed, role="admin"),
                    m.StaffUserRow(
                        login="artem",
                        name="Артём",
                        password_hash=hashed,
                        role="barber",
                        barber_id=artem.id,
                    ),
                ]
            )
            await s.commit()
            world.artem, world.egor = artem.id, egor.id
            world.haircut, world.beard = haircut.id, beard.id
        return world

    async def add_client(self, phone: str | None = None, name: str = "Пётр") -> int:
        phone = phone or f"+7916{next(_phones):07d}"
        async with make_session_factory(self.container.engine)() as s:
            row = m.ClientRow(name=name, phone=phone)
            s.add(row)
            await s.commit()
            return row.id

    async def add_booking(  # noqa: PLR0913 - test data builder
        self,
        barber_id: int,
        start: datetime,
        *,
        client_id: int | None = None,
        minutes: int = 60,
        status: str = "confirmed",
        channel: str = "web",
        price: int = 1800,
    ) -> int:
        client_id = client_id or await self.add_client()
        async with make_session_factory(self.container.engine)() as s:
            row = m.BookingRow(
                barber_id=barber_id,
                service_id=self.haircut if minutes == 60 else self.beard,
                client_id=client_id,
                starts_at=start,
                ends_at=start + timedelta(minutes=minutes),
                price=price,
                channel=channel,
                status=status,
            )
            s.add(row)
            await s.commit()
            return row.id


async def login_client(
    http: httpx.AsyncClient, phone: str = "+7 999 000-00-01", name: str = "Иван"
) -> dict[str, object]:
    challenge = (await http.post("/auth/phone/request", json={"phone": phone})).json()
    response = await http.post(
        "/auth/phone/confirm",
        json={"request_id": challenge["request_id"], "code": challenge["demo_code"], "name": name},
    )
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


async def login_staff(http: httpx.AsyncClient, login: str) -> None:
    response = await http.post("/admin/auth/login", json={"login": login, "password": PASSWORD})
    assert response.status_code == 200, response.text
