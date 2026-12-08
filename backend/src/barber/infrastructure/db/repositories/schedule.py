from collections.abc import Sequence
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from barber.application.ports import BarberSchedule
from barber.domain.schedule import ExceptionKind, ScheduleException, WeeklyShift
from barber.infrastructure.db.models import ScheduleExceptionRow, WeeklyShiftRow


def to_exception(row: ScheduleExceptionRow) -> ScheduleException:
    return ScheduleException(
        id=row.id,
        kind=ExceptionKind(row.kind),
        date_from=row.date_from,
        date_to=row.date_to,
        start_time=row.start_time,
        end_time=row.end_time,
        note=row.note,
    )


class SqlSchedules:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def schedules(
        self, barber_ids: Sequence[int], date_from: date, date_to: date
    ) -> dict[int, BarberSchedule]:
        result = {b: BarberSchedule([], []) for b in barber_ids}
        shifts = await self._s.scalars(
            select(WeeklyShiftRow)
            .where(WeeklyShiftRow.barber_id.in_(barber_ids))
            .order_by(WeeklyShiftRow.weekday, WeeklyShiftRow.start_time)
        )
        for s in shifts:
            result[s.barber_id].weekly.append(WeeklyShift(s.weekday, s.start_time, s.end_time))
        exceptions = await self._s.scalars(
            select(ScheduleExceptionRow)
            .where(
                ScheduleExceptionRow.barber_id.in_(barber_ids),
                ScheduleExceptionRow.date_to >= date_from,
                ScheduleExceptionRow.date_from <= date_to,
            )
            .order_by(ScheduleExceptionRow.date_from, ScheduleExceptionRow.id)
        )
        for e in exceptions:
            result[e.barber_id].exceptions.append(to_exception(e))
        return result

    async def replace_weekly(self, barber_id: int, shifts: Sequence[WeeklyShift]) -> None:
        await self._s.execute(delete(WeeklyShiftRow).where(WeeklyShiftRow.barber_id == barber_id))
        self._s.add_all(
            WeeklyShiftRow(
                barber_id=barber_id, weekday=s.weekday, start_time=s.start, end_time=s.end
            )
            for s in shifts
        )
        await self._s.flush()

    async def add_exception(
        self, barber_id: int, exception: ScheduleException
    ) -> ScheduleException:
        row = ScheduleExceptionRow(
            barber_id=barber_id,
            kind=exception.kind,
            date_from=exception.date_from,
            date_to=exception.date_to,
            start_time=exception.start_time,
            end_time=exception.end_time,
            note=exception.note,
        )
        self._s.add(row)
        await self._s.flush()
        return to_exception(row)

    async def delete_exception(self, barber_id: int, exception_id: int) -> bool:
        result = await self._s.execute(
            delete(ScheduleExceptionRow)
            .where(
                ScheduleExceptionRow.id == exception_id,
                ScheduleExceptionRow.barber_id == barber_id,
            )
            .returning(ScheduleExceptionRow.id)
        )
        return result.first() is not None
