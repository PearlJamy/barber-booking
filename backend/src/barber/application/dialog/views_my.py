"""Screens of «Мои записи»: the list, one booking, cancellation question."""

from barber.application.dialog import texts
from barber.application.dialog.screen import Keyboard, Screen
from barber.application.dialog.state import DialogState
from barber.application.dialog.turn import Turn, nav, paged
from barber.domain.booking import Booking, BookingStatus
from barber.domain.errors import NotFoundError


async def _booking(t: Turn, s: DialogState) -> Booking:
    client = await t.client()
    if client is None or s.booking_id is None:
        raise NotFoundError(texts.NOT_FOUND)
    return await t.bookings.client_booking(s.booking_id, client.id)


async def _describe(t: Turn, booking: Booking) -> str:
    barbers, services = await t.barbers(), await t.services()
    return texts.BOOKING.format(
        service=services[booking.service_id].name,
        barber=barbers[booking.barber_id].name,
        when=texts.when(t.ctx.local(booking.period.start)),
        price=texts.price(booking.price),
    )


async def my(t: Turn, s: DialogState) -> Screen:
    kb = Keyboard(s.nonce)
    client = await t.client()
    if client is None:
        kb.row(kb.scoped(texts.PHONE_LINK, "phone"))
        kb.row(kb.global_(texts.HOME, "menu"))
        return Screen(texts.NOT_LINKED, kb.build())
    now = t.ctx.now()
    upcoming = sorted(
        (
            b
            for b in await t.uow.bookings.for_client(client.id)
            if b.status == BookingStatus.CONFIRMED and b.period.end > now
        ),
        key=lambda b: b.period.start,
    )
    services = await t.services()
    today = t.ctx.today()
    buttons = []
    for booking in upcoming:
        start = t.ctx.local(booking.period.start)
        label = f"{texts.day_short(start.date(), today)} {texts.clock(start)}, "
        label += services[booking.service_id].name
        buttons.append(kb.scoped(label[: t.profile.max_label], "bk", str(booking.id)))
    paged(kb, buttons, 1, page=s.page, profile=t.profile)
    kb.row(kb.global_(texts.BOOK, "book"), kb.global_(texts.HOME, "menu"))
    if not upcoming:
        return Screen(texts.NO_BOOKINGS, kb.build())
    lines = "\n\n".join([await _describe(t, b) for b in upcoming])
    return Screen(texts.BOOKINGS.format(lines=lines), kb.build())


async def booking(t: Turn, s: DialogState) -> Screen:
    item = await _booking(t, s)
    kb = Keyboard(s.nonce)
    details = await _describe(t, item)
    deadline = t.ctx.local(item.changeable_until(t.ctx.policy))
    if item.status != BookingStatus.CONFIRMED:
        note = texts.NOT_ACTIVE
    elif t.ctx.now() > deadline:
        note = texts.CHANGE_CLOSED.format(phone=t.shop.phone)
    else:
        note = texts.CHANGE_UNTIL.format(deadline=texts.when(deadline))
        kb.row(kb.scoped(texts.MOVE_BUTTON, "mv"), kb.scoped(texts.CANCEL_BUTTON, "cx"))
    return Screen(f"{details}\n\n{note}", nav(kb).build())


async def cancel(t: Turn, s: DialogState) -> Screen:
    item = await _booking(t, s)
    kb = Keyboard(s.nonce)
    kb.row(
        kb.scoped(texts.CANCEL_YES, "cxy", primary=True),
        kb.scoped(texts.CANCEL_NO, "back"),
    )
    kb.row(kb.global_(texts.HOME, "menu"))
    return Screen(f"{texts.CANCEL_ASK}\n\n{await _describe(t, item)}", kb.build())
