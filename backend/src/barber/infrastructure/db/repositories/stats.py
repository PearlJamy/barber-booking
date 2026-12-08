from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from barber.application.ports import BookingFacts
from barber.domain.booking import BookingStatus, Channel
from barber.domain.time_range import TimeRange
from barber.infrastructure.db.models import BookingRow


class SqlStats:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def facts(self, window: TimeRange) -> list[BookingFacts]:
        first_visit = (
            select(BookingRow.client_id, func.min(BookingRow.starts_at).label("first_at"))
            .where(BookingRow.status != BookingStatus.CANCELLED)
            .group_by(BookingRow.client_id)
            .subquery()
        )
        rows = await self._s.execute(
            select(BookingRow, first_visit.c.first_at)
            .outerjoin(first_visit, first_visit.c.client_id == BookingRow.client_id)
            .where(BookingRow.starts_at >= window.start, BookingRow.starts_at < window.end)
        )
        return [
            BookingFacts(
                barber_id=b.barber_id,
                service_id=b.service_id,
                client_id=b.client_id,
                start=b.starts_at,
                minutes=int((b.ends_at - b.starts_at).total_seconds() // 60),
                price=b.price,
                status=b.status,
                channel=Channel(b.channel),
                first_visit=first_at == b.starts_at,
            )
            for b, first_at in rows.tuples()
        ]
