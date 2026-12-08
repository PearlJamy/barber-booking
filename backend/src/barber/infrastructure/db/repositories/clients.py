from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from barber.application.ports import PhoneChallenge
from barber.domain.booking import Channel
from barber.domain.clients import Client
from barber.infrastructure.db.models import ClientAccountRow, ClientRow, PhoneChallengeRow


def to_client(row: ClientRow) -> Client:
    return Client(id=row.id, name=row.name, phone=row.phone, created_at=row.created_at)


class SqlClients:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, client_id: int) -> Client | None:
        row = await self._s.get(ClientRow, client_id)
        return to_client(row) if row else None

    async def many(self, client_ids: Sequence[int]) -> dict[int, Client]:
        if not client_ids:
            return {}
        rows = await self._s.scalars(select(ClientRow).where(ClientRow.id.in_(set(client_ids))))
        return {r.id: to_client(r) for r in rows}

    async def by_phone(self, phone: str) -> Client | None:
        row = await self._s.scalar(select(ClientRow).where(ClientRow.phone == phone))
        return to_client(row) if row else None

    async def add(self, name: str, phone: str) -> Client:
        # Concurrent first visits with one phone converge on a single client row.
        stmt = (
            insert(ClientRow)
            .values(name=name, phone=phone)
            .on_conflict_do_update(index_elements=["phone"], set_={"name": name})
            .returning(ClientRow)
        )
        row = (await self._s.scalars(stmt)).one()
        return to_client(row)

    async def rename(self, client_id: int, name: str) -> None:
        await self._s.execute(update(ClientRow).where(ClientRow.id == client_id).values(name=name))

    async def by_account(self, channel: Channel, external_id: str) -> Client | None:
        row = await self._s.scalar(
            select(ClientRow)
            .join(ClientAccountRow, ClientAccountRow.client_id == ClientRow.id)
            .where(ClientAccountRow.channel == channel, ClientAccountRow.external_id == external_id)
        )
        return to_client(row) if row else None

    async def link_account(self, client_id: int, channel: Channel, external_id: str) -> None:
        stmt = insert(ClientAccountRow).values(
            channel=channel, external_id=external_id, client_id=client_id
        )
        await self._s.execute(
            stmt.on_conflict_do_update(
                index_elements=["channel", "external_id"], set_={"client_id": client_id}
            )
        )

    async def accounts(self, client_id: int) -> dict[Channel, str]:
        rows = await self._s.scalars(
            select(ClientAccountRow).where(ClientAccountRow.client_id == client_id)
        )
        return {Channel(r.channel): r.external_id for r in rows}


class SqlChallenges:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, challenge: PhoneChallenge) -> None:
        self._s.add(
            PhoneChallengeRow(
                id=challenge.id,
                phone=challenge.phone,
                code_hash=challenge.code_hash,
                created_at=challenge.created_at,
                expires_at=challenge.expires_at,
            )
        )
        await self._s.flush()

    async def get(self, challenge_id: str) -> PhoneChallenge | None:
        row = await self._s.get(PhoneChallengeRow, challenge_id)
        if row is None:
            return None
        return PhoneChallenge(
            row.id,
            row.phone,
            row.code_hash,
            row.created_at,
            row.expires_at,
            row.attempts,
            row.consumed,
        )

    async def save(self, challenge: PhoneChallenge) -> None:
        await self._s.execute(
            update(PhoneChallengeRow)
            .where(PhoneChallengeRow.id == challenge.id)
            .values(attempts=challenge.attempts, consumed=challenge.consumed)
        )

    async def count_since(self, phone: str, since: datetime) -> int:
        count = await self._s.scalar(
            select(func.count())
            .select_from(PhoneChallengeRow)
            .where(PhoneChallengeRow.phone == phone, PhoneChallengeRow.created_at >= since)
        )
        return count or 0
