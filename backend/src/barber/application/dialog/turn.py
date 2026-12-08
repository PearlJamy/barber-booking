"""Everything one dialog turn needs: the open unit of work, use cases and keyboard helpers."""

from dataclasses import dataclass
from math import ceil

from barber.application.availability import Availability
from barber.application.booking import Bookings
from barber.application.context import ShopContext
from barber.application.dialog import texts
from barber.application.dialog.events import Chat
from barber.application.dialog.profile import ChannelProfile
from barber.application.dialog.screen import Button, Keyboard
from barber.application.dialog.texts import ShopInfo
from barber.application.identity import Identity
from barber.application.ports import UnitOfWork
from barber.domain.assignment import BarberPicker
from barber.domain.catalog import Barber, Service
from barber.domain.clients import Client

NAV_BUTTONS = 2


class NoCodeSender:
    """Bots never send codes: the messenger itself vouches for the phone."""

    async def send(self, phone: str, code: str) -> bool:
        del phone, code
        return False


@dataclass(frozen=True, slots=True)
class Turn:
    uow: UnitOfWork
    ctx: ShopContext
    picker: BarberPicker
    shop: ShopInfo
    profile: ChannelProfile
    chat: Chat

    @property
    def availability(self) -> Availability:
        return Availability(self.uow, self.ctx, self.picker)

    @property
    def bookings(self) -> Bookings:
        return Bookings(self.uow, self.ctx, self.picker)

    @property
    def identity(self) -> Identity:
        return Identity(self.uow, self.ctx, NoCodeSender())

    async def client(self) -> Client | None:
        return await self.identity.by_messenger(self.profile.channel, self.chat.user_id)

    async def barbers(self) -> dict[int, Barber]:
        return {b.id: b for b in await self.uow.catalog.barbers(include_inactive=True)}

    async def services(self) -> dict[int, Service]:
        return {s.id: s for s in await self.uow.catalog.services(include_inactive=True)}


def nav(kb: Keyboard) -> Keyboard:
    return kb.row(kb.scoped(texts.BACK, "back"), kb.global_(texts.HOME, "menu"))


def paged(
    kb: Keyboard, buttons: list[Button], width: int, *, page: int, profile: ChannelProfile
) -> Keyboard:
    """Lay buttons out in a grid; page them when the messenger's keyboard is too small.

    One row of up to two navigation buttons is always left free below the grid.
    """
    width = min(width, profile.max_width)
    rows_left = profile.max_rows - 1
    buttons_left = profile.max_buttons - NAV_BUTTONS
    whole = min(buttons_left, rows_left * width)
    if len(buttons) <= whole:
        return kb.grid(buttons, width)
    size = min(buttons_left - NAV_BUTTONS, (rows_left - 1) * width)
    pages = ceil(len(buttons) / size)
    page = min(max(page, 0), pages - 1)
    kb.grid(buttons[page * size : (page + 1) * size], width)
    pager = []
    if page > 0:
        pager.append(kb.scoped(texts.EARLIER, "pg", str(page - 1)))
    if page < pages - 1:
        pager.append(kb.scoped(texts.MORE, "pg", str(page + 1)))
    return kb.row(*pager)
