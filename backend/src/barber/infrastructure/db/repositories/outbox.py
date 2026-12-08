from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from barber.application.ports import OutboxMessage
from barber.domain.booking import Channel
from barber.infrastructure.db.models import OutboxRow

PENDING, SENT, FAILED, CANCELLED = "pending", "sent", "failed", "cancelled"


class SqlOutbox:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, messages: Sequence[OutboxMessage]) -> None:
        self._s.add_all(
            OutboxRow(
                booking_id=m.booking_id,
                client_id=m.client_id,
                channel=m.channel,
                kind=m.kind,
                due_at=m.due_at,
            )
            for m in messages
        )
        await self._s.flush()

    async def cancel_for_booking(self, booking_id: int) -> None:
        await self._s.execute(
            update(OutboxRow)
            .where(OutboxRow.booking_id == booking_id, OutboxRow.status == PENDING)
            .values(status=CANCELLED)
        )

    async def claim_due(self, now: datetime, limit: int) -> list[OutboxMessage]:
        """Locks due rows; parallel workers skip what another worker holds."""
        rows = await self._s.scalars(
            select(OutboxRow)
            .where(OutboxRow.status == PENDING, OutboxRow.due_at <= now)
            .order_by(OutboxRow.due_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return [
            OutboxMessage(
                id=r.id,
                booking_id=r.booking_id,
                client_id=r.client_id,
                channel=Channel(r.channel),
                kind=r.kind,
                due_at=r.due_at,
                attempts=r.attempts,
            )
            for r in rows
        ]

    async def mark_sent(self, message_id: int, at: datetime) -> None:
        await self._s.execute(
            update(OutboxRow).where(OutboxRow.id == message_id).values(status=SENT, sent_at=at)
        )

    async def mark_failed(self, message_id: int, error: str, retry_at: datetime | None) -> None:
        values: dict[str, object] = {
            "attempts": OutboxRow.attempts + 1,
            "last_error": error,
            "status": PENDING if retry_at else FAILED,
        }
        if retry_at:
            values["due_at"] = retry_at
        await self._s.execute(update(OutboxRow).where(OutboxRow.id == message_id).values(values))
