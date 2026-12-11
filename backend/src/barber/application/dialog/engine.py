"""The dialog engine: (state, event) -> (new state, screen), the same for every messenger."""

from collections.abc import Awaitable, Callable

from barber.application.context import ShopContext
from barber.application.dialog import actions, flow, texts
from barber.application.dialog import views_booking as vb
from barber.application.dialog import views_menu as vm
from barber.application.dialog import views_my as vmy
from barber.application.dialog.actions import Outcome
from barber.application.dialog.events import (
    Chat,
    Command,
    ContactShared,
    Event,
    Press,
    Start,
    TextEntered,
)
from barber.application.dialog.profile import ChannelProfile
from barber.application.dialog.screen import Action, Screen
from barber.application.dialog.state import DialogState, Step
from barber.application.dialog.texts import ShopInfo
from barber.application.dialog.turn import Turn
from barber.application.ports import UnitOfWorkFactory
from barber.domain.assignment import BarberPicker
from barber.domain.clients import normalize_phone
from barber.domain.errors import DomainError, InvalidPhoneError

View = Callable[[Turn, DialogState], Awaitable[Screen]]
VIEWS: dict[Step, View] = {
    Step.MENU: vm.menu,
    Step.CONTACTS: vm.contacts,
    Step.MODE: vm.mode,
    Step.BARBER: vb.barber,
    Step.SERVICE: vb.service,
    Step.DAY: vb.day,
    Step.TIME: vb.time,
    Step.RANGE: vb.day_range,
    Step.PART: vb.day_part,
    Step.NEAREST: vb.nearest,
    Step.CONFIRM: vb.confirm,
    Step.PHONE: vm.phone,
    Step.DONE: vm.done,
    Step.MY: vmy.my,
    Step.BOOKING: vmy.booking,
    Step.CANCEL: vmy.cancel,
}
COMMANDS = {"start": "menu", "menu": "menu", "my": "my", "book": "book", "contacts": "info"}


async def _press(t: Turn, s: DialogState, payload: str) -> Outcome:
    """Run a button. Unknown, foreign or outdated payloads only re-show the current step."""
    action = Action.decode(payload)
    if action is None:
        return Outcome(s, texts.STALE)
    if action.name in actions.GLOBAL:
        return await actions.GLOBAL[action.name](t, s, action.arg)
    steps, handler = actions.SCOPED.get(action.name, (frozenset(), actions.back))
    if s.step not in steps or action.nonce != s.nonce:
        return Outcome(s, texts.STALE)
    try:
        return await handler(t, s, action.arg)
    except (ValueError, KeyError):
        return Outcome(s, texts.STALE)


async def _text(t: Turn, s: DialogState, text: str) -> Outcome:
    if s.step != Step.PHONE:
        return Outcome(s, texts.USE_BUTTONS)
    try:
        normalize_phone(text)
    except InvalidPhoneError:
        hint = texts.PHONE_INVALID_OR_CONTACT if t.profile.contact_button else texts.PHONE_INVALID
        return Outcome(s, hint)
    return await actions.link_phone(t, s, text, "")


async def _contact(t: Turn, s: DialogState, contact: ContactShared) -> Outcome:
    if not contact.own:
        return Outcome(s, texts.CONTACT_NOT_OWN)
    return await actions.link_phone(t, s, contact.phone, contact.name)


async def apply(t: Turn, s: DialogState, event: Event) -> Outcome:
    match event:
        case Press(payload):
            return await _press(t, s, payload)
        case TextEntered(text):
            return await _text(t, s, text)
        case ContactShared():
            return await _contact(t, s, event)
        case Command(name) if name in COMMANDS:
            return await actions.GLOBAL[COMMANDS[name]](t, s, "")
        case Start() | Command():
            return await actions.menu(t, s, "")


class Dialog:
    """Booking conversation of one messenger. Stateless: the caller keeps the state."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        ctx: ShopContext,
        picker: BarberPicker,
        shop: ShopInfo,
        profile: ChannelProfile,
    ) -> None:
        self._uow_factory = uow_factory
        self._ctx = ctx
        self._picker = picker
        self._shop = shop
        self.profile = profile

    async def handle(
        self, chat: Chat, state: DialogState, event: Event
    ) -> tuple[DialogState, Screen]:
        async with self._uow_factory() as uow:
            turn = Turn(uow, self._ctx, self._picker, self._shop, self.profile, chat)
            try:
                outcome = await apply(turn, state, event)
            except DomainError as error:
                outcome = Outcome(flow.recover(state, error), error.message)
        new_state = outcome.state.next_nonce()
        new_state, screen = await self.render(chat, new_state)
        left_phone = state.step == Step.PHONE and new_state.step != Step.PHONE
        if left_phone and self.profile.contact_button:
            screen = screen.with_keyboard_removed()
        return new_state, screen.with_notice(outcome.notice)

    async def render(self, chat: Chat, state: DialogState) -> tuple[DialogState, Screen]:
        """Draw the step; if its data is gone (booking deleted, service hidden), fall back."""
        async with self._uow_factory() as uow:
            turn = Turn(uow, self._ctx, self._picker, self._shop, self.profile, chat)
            try:
                return state, await VIEWS[state.step](turn, state)
            except DomainError as error:
                home = DialogState(nonce=state.nonce)
                screen = await vm.menu(turn, home)
                return home, screen.with_notice(error.message)
