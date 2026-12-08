from datetime import UTC, datetime

from fastapi import APIRouter, Response, status

from barber.application.booking import BookingRequest, Bookings
from barber.domain.booking import Channel
from barber.entrypoints.api.deps import ClientDep, ContainerDep, UowDep
from barber.entrypoints.api.presenters import booking_out
from barber.entrypoints.api.schemas.public import BookingIn, BookingOut, RescheduleIn

router = APIRouter(tags=["bookings"])


def _bookings(container: ContainerDep, uow: UowDep) -> Bookings:
    return Bookings(uow, container.ctx, container.picker)


@router.post("/bookings", status_code=status.HTTP_201_CREATED)
async def create(
    body: BookingIn, client: ClientDep, container: ContainerDep, uow: UowDep
) -> BookingOut:
    request = BookingRequest(
        client_id=client.id,
        service_id=body.service_id,
        barber_id=body.barber_id,
        start=body.start,
        channel=Channel.WEB,
        comment=body.comment,
    )
    booking = await _bookings(container, uow).create(request)
    await uow.commit()
    return await booking_out(uow, container.ctx, booking)


@router.get("/me/bookings")
async def my_bookings(client: ClientDep, container: ContainerDep, uow: UowDep) -> list[BookingOut]:
    now = container.ctx.now()
    bookings = await uow.bookings.for_client(client.id)
    upcoming = sorted((b for b in bookings if b.period.end >= now), key=lambda b: b.period.start)
    past = [b for b in bookings if b.period.end < now]
    return [await booking_out(uow, container.ctx, b) for b in [*upcoming, *past]]


@router.post("/me/bookings/{booking_id}/cancel")
async def cancel(
    booking_id: int, client: ClientDep, container: ContainerDep, uow: UowDep
) -> BookingOut:
    booking = await _bookings(container, uow).cancel_by_client(booking_id, client.id)
    await uow.commit()
    return await booking_out(uow, container.ctx, booking)


@router.post("/me/bookings/{booking_id}/reschedule")
async def reschedule(
    booking_id: int, body: RescheduleIn, client: ClientDep, container: ContainerDep, uow: UowDep
) -> BookingOut:
    booking = await _bookings(container, uow).reschedule(
        booking_id, client.id, body.start, body.barber_id
    )
    await uow.commit()
    return await booking_out(uow, container.ctx, booking)


def _ics_time(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


@router.get("/me/bookings/{booking_id}/ics", response_class=Response)
async def calendar_file(
    booking_id: int, client: ClientDep, container: ContainerDep, uow: UowDep
) -> Response:
    booking = await _bookings(container, uow).client_booking(booking_id, client.id)
    out = await booking_out(uow, container.ctx, booking)
    s = container.settings
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//barber-booking//RU",
        "BEGIN:VEVENT",
        f"UID:booking-{out.id}@barber-booking",
        f"DTSTAMP:{_ics_time(container.ctx.now())}",
        f"DTSTART:{_ics_time(out.start)}",
        f"DTEND:{_ics_time(out.end)}",
        f"SUMMARY:{out.service.name} — {s.shop_name}",
        f"DESCRIPTION:Мастер: {out.barber.name}",
        f"LOCATION:{s.shop_address}\\, м. {s.shop_metro}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    headers = {"Content-Disposition": f'attachment; filename="booking-{out.id}.ics"'}
    return Response("\r\n".join(lines) + "\r\n", media_type="text/calendar", headers=headers)
