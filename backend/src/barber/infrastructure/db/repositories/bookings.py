from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from barber.domain.booking import Booking, BookingStatus, Channel
from barber.domain.errors import SlotTakenError
from barber.domain.time_range import TimeRange
from barber.infrastructure.db.models import BookingRow

EXCLUSION_VIOLATION = "23P01"


def to_booking(row: BookingRow) -> Booking:
    return Booking(
        id=row.id,
        barber_id=row.barber_id,
        service_id=row.service_id,
        client_id=row.client_id,
        period=TimeRange(row.starts_at, row.ends_at),
        price=row.price,
        channel=Channel(row.channel),
        status=BookingStatus(row.status),
        comment=row.comment,
        created_at=row.created_at,
    )


def _overlapping(window: TimeRange) -> Select[BookingRow]:
    return select(BookingRow).where(
        BookingRow.starts_at < window.end, BookingRow.ends_at > window.start
    )


def _is_overlap(error: IntegrityError) -> bool:
    return getattr(error.orig, "sqlstate", None) == EXCLUSION_VIOLATION or (
        "bookings_no_overlap" in str(error.orig)
    )


class SqlBookings:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, booking_id: int, *, for_update: bool = False) -> Booking | None:
        query = select(BookingRow).where(BookingRow.id == booking_id)
        if for_update:
            query = query.with_for_update()
        row = await self._s.scalar(query)
        return to_booking(row) if row else None

    async def busy(
        self, barber_ids: Sequence[int], window: TimeRange, *, exclude_id: int | None = None
    ) -> dict[int, list[TimeRange]]:
        query = _overlapping(window).where(
            BookingRow.barber_id.in_(barber_ids), BookingRow.status != BookingStatus.CANCELLED
        )
        if exclude_id is not None:
            query = query.where(BookingRow.id != exclude_id)
        result: dict[int, list[TimeRange]] = {b: [] for b in barber_ids}
        for row in await self._s.scalars(query.order_by(BookingRow.starts_at)):
            result[row.barber_id].append(TimeRange(row.starts_at, row.ends_at))
        return result

    async def add(self, booking: Booking) -> Booking:
        row = BookingRow(
            barber_id=booking.barber_id,
            service_id=booking.service_id,
            client_id=booking.client_id,
            starts_at=booking.period.start,
            ends_at=booking.period.end,
            price=booking.price,
            channel=booking.channel,
            status=booking.status,
            comment=booking.comment,
        )
        await self._flush_guarded(row)
        return to_booking(row)

    async def update(self, booking: Booking) -> Booking:
        row = await self._s.get_one(BookingRow, booking.id)
        row.barber_id, row.price, row.status = booking.barber_id, booking.price, booking.status
        row.starts_at, row.ends_at = booking.period.start, booking.period.end
        await self._flush_guarded(row)
        return to_booking(row)

    async def _flush_guarded(self, row: BookingRow) -> None:
        """Flush inside a savepoint so a rejected overlap leaves the transaction usable."""
        try:
            async with self._s.begin_nested():
                self._s.add(row)
        except IntegrityError as exc:
            if _is_overlap(exc):
                raise SlotTakenError from exc
            raise
        await self._s.refresh(row)

    async def for_client(self, client_id: int) -> list[Booking]:
        rows = await self._s.scalars(
            select(BookingRow)
            .where(BookingRow.client_id == client_id)
            .order_by(BookingRow.starts_at.desc())
        )
        return [to_booking(r) for r in rows]

    async def in_window(self, window: TimeRange, barber_ids: Sequence[int]) -> list[Booking]:
        rows = await self._s.scalars(
            _overlapping(window)
            .where(BookingRow.barber_id.in_(barber_ids))
            .order_by(BookingRow.starts_at, BookingRow.id)
        )
        return [to_booking(r) for r in rows]

    async def count(self) -> int:
        return await self._s.scalar(select(func.count()).select_from(BookingRow)) or 0
