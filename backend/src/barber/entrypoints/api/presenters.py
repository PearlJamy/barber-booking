from dataclasses import replace

from barber.application.context import ShopContext
from barber.application.ports import UnitOfWork
from barber.domain.booking import Booking
from barber.domain.errors import NotFoundError
from barber.domain.time_range import TimeRange
from barber.entrypoints.api.schemas.public import BookingOut


async def booking_out(uow: UnitOfWork, ctx: ShopContext, booking: Booking) -> BookingOut:
    barber = await uow.catalog.barber(booking.barber_id)
    service = await uow.catalog.service(booking.service_id)
    if barber is None or service is None:
        raise NotFoundError
    until = ctx.local(booking.changeable_until(ctx.policy))
    return BookingOut.of(localized(ctx, booking), barber, service, until)


def localized(ctx: ShopContext, booking: Booking) -> Booking:
    """Times in the shop's zone, so clients see +03:00 rather than UTC."""
    period = TimeRange(ctx.local(booking.period.start), ctx.local(booking.period.end))
    return replace(booking, period=period)
