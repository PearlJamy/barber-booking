from dataclasses import dataclass

from barber.domain.staff import Role


@dataclass(frozen=True, slots=True)
class DemoAccount:
    login: str
    password: str
    role: Role
    name: str
    barber_slug: str | None = None


DEMO_ACCOUNTS = (
    DemoAccount("owner", "owner-demo", Role.OWNER, "Владелец"),
    DemoAccount("admin", "admin-demo", Role.ADMIN, "Администратор"),
    DemoAccount("artem", "barber-demo", Role.BARBER, "Артём Соколов", "artem"),
)
