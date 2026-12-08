from dataclasses import dataclass
from datetime import datetime, timedelta

from barber.application.availability import Availability
from barber.application.context import ShopContext
from barber.application.extensions import NoWaitlist, Waitlist
from barber.application.ports import OutboxMessage, UnitOfWork
from barber.domain.assignment import BarberPicker, Candidate
from barber.domain.booking import Booking, BookingStatus, Channel, ensure_bookable
from barber.domain.catalog import Barber, Service
from barber.domain.errors import (
    ForbiddenError,
    NoFreeBarberError,
    NotFoundError,
    OutsideScheduleError,
    SlotTakenError,
)
from barber.domain.slots import fits
from barber.domain.staff import Permission, StaffUser
from barber.domain.time_range import TimeRange


@dataclass(frozen=True, slots=True)
class BookingRequest:
    client_id: int
    service_id: int
    barber_id: int | None
    start: datetime
    channel: Channel
    comment: str = ""


class Bookings:
    """Create, move, cancel and close bookings. The caller commits the unit of work."""

    def __init__(
        self,
        uow: UnitOfWork,
        ctx: ShopContext,
        picker: BarberPicker,
        waitlist: Waitlist | None = None,
    ) -> None:
        self._uow = uow
        self._ctx = ctx
        self._picker = picker
        self._availability = Availability(uow, ctx, picker)
        self._waitlist = waitlist or NoWaitlist()

    async def create(self, request: BookingRequest) -> Booking:
        service = await self._availability.service(request.service_id)
        start = self._ctx.local(request.start)
        ensure_bookable(start, self._ctx.now(), self._ctx.policy)
        period = TimeRange(start, start + timedelta(minutes=service.duration_min))
        draft = Booking(
            id=None,
            barber_id=0,
            service_id=service.id,
            client_id=request.client_id,
            period=period,
            price=0,
            channel=request.channel,
            comment=request.comment.strip(),
        )
        booking = await self._place(draft, service, request.barber_id)
        await self._plan_reminders(booking)
        return booking

    async def reschedule(
        self, booking_id: int, client_id: int, start: datetime, barber_id: int | None
    ) -> Booking:
        current = await self.client_booking(booking_id, client_id, for_update=True)
        current.ensure_changeable(self._ctx.now(), self._ctx.policy)
        service = await self._availability.service(current.service_id)
        start = self._ctx.local(start)
        ensure_bookable(start, self._ctx.now(), self._ctx.policy)
        period = TimeRange(start, start + timedelta(minutes=service.duration_min))
        moved = await self._place(current.moved_to(0, period, 0), service, barber_id)
        await self._uow.outbox.cancel_for_booking(booking_id)
        await self._plan_reminders(moved)
        return moved

    async def cancel_by_client(self, booking_id: int, client_id: int) -> Booking:
        booking = await self.client_booking(booking_id, client_id, for_update=True)
        booking.ensure_changeable(self._ctx.now(), self._ctx.policy)
        return await self._close(booking, BookingStatus.CANCELLED)

    async def set_status(self, booking_id: int, status: BookingStatus, staff: StaffUser) -> Booking:
        booking = await self._uow.bookings.get(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Запись не найдена")
        staff.require(Permission.BOOKINGS_OUTCOME)
        staff.require_barber_scope(booking.barber_id)
        if status == BookingStatus.CANCELLED and not staff.can(Permission.BOOKINGS_CREATE):
            raise ForbiddenError
        return await self._close(booking, status)

    async def client_booking(
        self, booking_id: int, client_id: int, *, for_update: bool = False
    ) -> Booking:
        booking = await self._uow.bookings.get(booking_id, for_update=for_update)
        if booking is None or booking.client_id != client_id:
            raise NotFoundError("Запись не найдена")
        return booking

    async def _close(self, booking: Booking, status: BookingStatus) -> Booking:
        updated = await self._uow.bookings.update(booking.with_status(status, self._ctx.now()))
        await self._uow.outbox.cancel_for_booking(updated.id or 0)
        if status == BookingStatus.CANCELLED:
            await self._waitlist.on_slot_released(updated)
        return updated

    async def _place(self, draft: Booking, service: Service, barber_id: int | None) -> Booking:
        if barber_id is not None:
            barber = (await self._availability.barbers(barber_id))[0]
            await self._ensure_fits(draft, barber)
            return await self._save(draft, service, barber)
        for barber in await self._ranked_candidates(draft):
            try:
                booking = await self._save(draft, service, barber)
            except SlotTakenError:
                continue
            await self._uow.catalog.mark_auto_assigned(barber.id, self._ctx.now())
            return booking
        raise NoFreeBarberError

    async def _save(self, draft: Booking, service: Service, barber: Barber) -> Booking:
        prices = await self._uow.catalog.price_list()
        booking = draft.moved_to(barber.id, draft.period, prices.price(service, barber))
        if booking.id is None:
            return await self._uow.bookings.add(booking)
        return await self._uow.bookings.update(booking)

    async def _ensure_fits(self, draft: Booking, barber: Barber) -> None:
        day = draft.period.start.date()
        plan = (await self._availability.plans([barber.id], [day], exclude_booking=draft.id))[day]
        if not fits(draft.period, plan.working.get(barber.id, []), []):
            raise OutsideScheduleError
        if not fits(draft.period, plan.working[barber.id], plan.busy.get(barber.id, [])):
            raise SlotTakenError

    async def _ranked_candidates(self, draft: Booking) -> list[Barber]:
        barbers = {b.id: b for b in await self._availability.barbers(None)}
        day = draft.period.start.date()
        plans = await self._availability.plans(list(barbers), [day], exclude_booking=draft.id)
        plan = plans[day]
        rotation = await self._uow.catalog.last_auto_assigned()
        candidates = [
            Candidate(b, plan.booked_minutes(b), rotation.get(b))
            for b in barbers
            if fits(draft.period, plan.working.get(b, []), plan.busy.get(b, []))
        ]
        if not candidates:
            raise NoFreeBarberError
        return [barbers[b] for b in self._picker.order(candidates)]

    async def _plan_reminders(self, booking: Booking) -> None:
        if booking.id is None:
            return
        now = self._ctx.now()
        messages = [
            OutboxMessage(
                id=None,
                booking_id=booking.id,
                client_id=booking.client_id,
                channel=booking.channel,
                kind=f"reminder_{int(offset.total_seconds() // 3600)}h",
                due_at=booking.period.start - offset,
            )
            for offset in self._ctx.policy.reminders
            if booking.period.start - offset > now
        ]
        await self._uow.outbox.add(messages)
