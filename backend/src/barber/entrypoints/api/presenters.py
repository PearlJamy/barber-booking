from barber.application.context import ShopContext
from barber.application.ports import UnitOfWork
from barber.domain.booking import Booking
from barber.domain.errors import NotFoundError
from barber.entrypoints.api.schemas.public import BookingOut


async def booking_out(uow: UnitOfWork, ctx: ShopContext, booking: Booking) -> BookingOut:
    barber = await uow.catalog.barber(booking.barber_id)
    service = await uow.catalog.service(booking.service_id)
    if barber is None or service is None:
        raise NotFoundError
    until = booking.changeable_until(ctx.policy)
    return BookingOut.of(booking, barber, service, until)
