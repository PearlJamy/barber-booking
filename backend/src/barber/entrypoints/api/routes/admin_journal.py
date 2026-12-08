from datetime import date

from fastapi import APIRouter, status

from barber.application.booking import BookingRequest, Bookings
from barber.application.context import ShopContext
from barber.application.identity import Identity
from barber.application.journal import Journal, JournalEntry
from barber.application.ports import UnitOfWork
from barber.domain.booking import Booking, BookingStatus, Channel
from barber.domain.errors import NotFoundError
from barber.domain.staff import Permission
from barber.entrypoints.api.deps import ContainerDep, StaffDep, UowDep
from barber.entrypoints.api.presenters import localized
from barber.entrypoints.api.schemas.admin import (
    AdminBookingIn,
    IntervalOut,
    JournalBookingOut,
    JournalOut,
    NamedOut,
    PersonOut,
    StatusIn,
    WorkingOut,
)
from barber.entrypoints.api.schemas.public import BarberRefOut

router = APIRouter(prefix="/admin", tags=["admin journal"])


def entry_out(ctx: ShopContext, e: JournalEntry) -> JournalBookingOut:
    b = localized(ctx, e.booking)
    return JournalBookingOut(
        id=b.id or 0,
        barber_id=b.barber_id,
        start=b.period.start,
        end=b.period.end,
        status=b.status,
        channel=b.channel,
        client=PersonOut(id=e.client.id, name=e.client.name, phone=e.client.phone),
        service=NamedOut(id=e.service.id, name=e.service.name),
        price=b.price,
        comment=b.comment,
    )


async def _entry(uow: UnitOfWork, ctx: ShopContext, booking: Booking) -> JournalBookingOut:
    client = await uow.clients.get(booking.client_id)
    service = await uow.catalog.service(booking.service_id)
    if client is None or service is None:
        raise NotFoundError
    return entry_out(ctx, JournalEntry(booking, client, service))


@router.get("/journal")
async def journal(date: date, staff: StaffDep, container: ContainerDep, uow: UowDep) -> JournalOut:
    day = await Journal(uow, container.ctx, staff).day(date)
    return JournalOut(
        date=day.day,
        barbers=[BarberRefOut.of(b) for b in day.barbers],
        working=[
            WorkingOut(
                barber_id=b.id,
                intervals=[
                    IntervalOut(start=r.start, end=r.end) for r in day.working.get(b.id, [])
                ],
            )
            for b in day.barbers
        ],
        bookings=[entry_out(container.ctx, e) for e in day.entries],
    )


@router.post("/bookings", status_code=status.HTTP_201_CREATED)
async def create_booking(
    body: AdminBookingIn, staff: StaffDep, container: ContainerDep, uow: UowDep
) -> JournalBookingOut:
    staff.require(Permission.BOOKINGS_CREATE)
    identity = Identity(uow, container.ctx, container.code_sender)
    client = await identity.client_for_phone(body.client_phone, body.client_name)
    request = BookingRequest(
        client_id=client.id,
        service_id=body.service_id,
        barber_id=body.barber_id,
        start=body.start,
        channel=Channel.ADMIN,
        comment=body.comment,
    )
    booking = await Bookings(uow, container.ctx, container.picker).create(request)
    await uow.commit()
    return await _entry(uow, container.ctx, booking)


@router.post("/bookings/{booking_id}/status")
async def set_status(
    booking_id: int, body: StatusIn, staff: StaffDep, container: ContainerDep, uow: UowDep
) -> JournalBookingOut:
    bookings = Bookings(uow, container.ctx, container.picker)
    booking = await bookings.set_status(booking_id, BookingStatus(body.status), staff)
    await uow.commit()
    return await _entry(uow, container.ctx, booking)
