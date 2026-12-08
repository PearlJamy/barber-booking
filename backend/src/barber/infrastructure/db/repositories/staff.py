from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from barber.application.ports import StaffAccount
from barber.domain.staff import Role, StaffUser
from barber.infrastructure.db.models import StaffUserRow


def to_user(row: StaffUserRow) -> StaffUser:
    return StaffUser(
        id=row.id, login=row.login, name=row.name, role=Role(row.role), barber_id=row.barber_id
    )


class SqlStaff:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def by_login(self, login: str) -> StaffAccount | None:
        row = await self._s.scalar(select(StaffUserRow).where(StaffUserRow.login == login))
        return StaffAccount(to_user(row), row.password_hash, row.active) if row else None

    async def get(self, user_id: int) -> StaffUser | None:
        row = await self._s.get(StaffUserRow, user_id)
        return to_user(row) if row and row.active else None
