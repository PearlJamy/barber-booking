"""Screens outside the slot picking: menu, contacts, mode choice, phone request, result."""

from barber.application.dialog import texts
from barber.application.dialog.screen import Keyboard, Screen
from barber.application.dialog.state import DialogState, Mode
from barber.application.dialog.turn import Turn, nav
from barber.domain.errors import NotFoundError


def _shop_address(t: Turn) -> str:
    return f"{t.shop.address}, м. {t.shop.metro}"


async def menu(t: Turn, s: DialogState) -> Screen:
    kb = Keyboard(s.nonce)
    kb.row(kb.global_(texts.BOOK, "book"))
    kb.row(kb.global_(texts.MY, "my"), kb.global_(texts.CONTACTS, "info"))
    return Screen(texts.MENU.format(shop=t.shop.name), kb.build())


async def contacts(t: Turn, s: DialogState) -> Screen:
    shop = t.shop
    text = texts.CONTACTS_TEXT.format(
        shop=shop.name,
        address=shop.address,
        metro=shop.metro,
        opens=shop.opens_at,
        closes=shop.closes_at,
        phone=shop.phone,
    )
    kb = Keyboard(s.nonce)
    kb.row(kb.global_(texts.BOOK, "book"), kb.global_(texts.HOME, "menu"))
    return Screen(text, kb.build())


async def mode(t: Turn, s: DialogState) -> Screen:
    del t
    kb = Keyboard(s.nonce)
    kb.row(kb.scoped(texts.MODE_BARBER, "mode", Mode.BARBER))
    kb.row(kb.scoped(texts.MODE_ANY, "mode", Mode.ANY))
    kb.row(kb.scoped(texts.MODE_NEAREST, "mode", Mode.NEAREST))
    return Screen(texts.MODE, nav(kb).build())


async def phone(t: Turn, s: DialogState) -> Screen:
    why = texts.PHONE_WHY_LIST if s.draft.start is None else texts.PHONE_WHY_BOOK
    how = texts.PHONE_HOW_CONTACT if t.profile.contact_button else texts.PHONE_HOW_TEXT
    keyboard = nav(Keyboard(s.nonce)).build()
    return Screen(f"{why} {how}", keyboard, request_contact=t.profile.contact_button)


async def done(t: Turn, s: DialogState) -> Screen:
    booking = await t.uow.bookings.get(s.booking_id or 0)
    if booking is None:
        raise NotFoundError("Запись не найдена")
    barbers, services = await t.barbers(), await t.services()
    fields = {
        "service": services[booking.service_id].name,
        "barber": barbers[booking.barber_id].name,
        "when": texts.when(t.ctx.local(booking.period.start)),
    }
    if s.draft.reschedule_id is not None:
        text = texts.MOVED.format(**fields)
    else:
        text = texts.DONE.format(
            **fields, price=texts.price(booking.price), address=_shop_address(t)
        )
    kb = Keyboard(s.nonce)
    kb.row(kb.global_(texts.MY, "my"), kb.global_(texts.HOME, "menu"))
    return Screen(text, kb.build())
