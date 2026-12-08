"""Button actions: each one validates its argument, calls a use case and picks the next step."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from barber.application.booking import BookingRequest
from barber.application.dialog import flow, texts
from barber.application.dialog.state import DialogState, Draft, Mode, Step
from barber.application.dialog.turn import Turn
from barber.domain.clients import Client, normalize_phone
from barber.domain.errors import NotFoundError


@dataclass(frozen=True, slots=True)
class Outcome:
    state: DialogState
    notice: str | None = None


Handler = Callable[[Turn, DialogState, str], Awaitable[Outcome]]


async def _client(t: Turn) -> Client:
    client = await t.client()
    if client is None:
        raise NotFoundError(texts.NOT_FOUND)
    return client


async def menu(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t, arg
    return Outcome(DialogState(nonce=s.nonce))


async def book(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t, arg
    return Outcome(s.go(Step.MODE, draft=Draft(), booking_id=None))


async def my(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t, arg
    return Outcome(s.go(Step.MY, draft=Draft(), booking_id=None))


async def contacts(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t, arg
    return Outcome(s.go(Step.CONTACTS, draft=Draft()))


async def back(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t, arg
    return Outcome(flow.back(s))


async def page(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t
    return Outcome(s.go(s.step, page=max(int(arg), 0)))


async def mode(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t
    chosen = Mode(arg)
    target = Step.BARBER if chosen == Mode.BARBER else Step.SERVICE
    return Outcome(s.go(target, draft=Draft(mode=chosen)))


async def barber(t: Turn, s: DialogState, arg: str) -> Outcome:
    chosen = (await t.availability.barbers(int(arg)))[0]
    return Outcome(s.go(Step.SERVICE).with_draft(barber_id=chosen.id))


async def service(t: Turn, s: DialogState, arg: str) -> Outcome:
    chosen = await t.availability.service(int(arg))
    target = Step.RANGE if s.draft.mode == Mode.NEAREST else Step.DAY
    return Outcome(s.go(target).with_draft(service_id=chosen.id))


async def day(t: Turn, s: DialogState, arg: str) -> Outcome:
    chosen = flow.decode_day(arg)
    if chosen not in t.ctx.horizon():
        raise ValueError(arg)
    return Outcome(s.go(Step.TIME).with_draft(day=chosen))


async def time(t: Turn, s: DialogState, arg: str) -> Outcome:
    start = flow.decode_moment(arg, t.ctx.tz)
    return Outcome(s.go(Step.CONFIRM).with_draft(start=start))


async def days(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t
    if arg not in flow.DAY_PRESETS:
        raise ValueError(arg)
    return Outcome(s.go(Step.PART).with_draft(days=arg))


async def part(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t
    if arg not in flow.PART_PRESETS:
        raise ValueError(arg)
    return Outcome(s.go(Step.NEAREST).with_draft(part=arg))


async def nearest(t: Turn, s: DialogState, arg: str) -> Outcome:
    moment, _, barber_id = arg.partition(":")
    start = flow.decode_moment(moment, t.ctx.tz)
    chosen = (await t.availability.barbers(int(barber_id)))[0]
    return Outcome(s.go(Step.CONFIRM).with_draft(start=start, barber_id=chosen.id))


async def place(t: Turn, s: DialogState, client: Client) -> Outcome:
    """Create the booking (or move it) for a known client and finish the flow."""
    draft = s.draft
    if draft.service_id is None or draft.start is None:
        raise NotFoundError("Время не выбрано")
    barber_id = None if draft.mode == Mode.ANY else draft.barber_id
    if draft.reschedule_id is not None:
        placed = await t.bookings.reschedule(draft.reschedule_id, client.id, draft.start, barber_id)
    else:
        request = BookingRequest(
            client.id, draft.service_id, barber_id, draft.start, t.profile.channel
        )
        placed = await t.bookings.create(request)
    await t.uow.commit()
    return Outcome(s.go(Step.DONE, booking_id=placed.id))


async def confirm(t: Turn, s: DialogState, arg: str) -> Outcome:
    del arg
    client = await t.client()
    if client is None:
        return Outcome(s.go(Step.PHONE))
    return await place(t, s, client)


async def ask_phone(t: Turn, s: DialogState, arg: str) -> Outcome:
    del t, arg
    return Outcome(s.go(Step.PHONE, draft=Draft()))


async def open_booking(t: Turn, s: DialogState, arg: str) -> Outcome:
    found = await t.bookings.client_booking(int(arg), (await _client(t)).id)
    return Outcome(s.go(Step.BOOKING, booking_id=found.id))


async def move(t: Turn, s: DialogState, arg: str) -> Outcome:
    del arg
    found = await t.bookings.client_booking(s.booking_id or 0, (await _client(t)).id)
    found.ensure_changeable(t.ctx.now(), t.ctx.policy)
    draft = Draft(
        mode=Mode.BARBER,
        barber_id=found.barber_id,
        service_id=found.service_id,
        reschedule_id=found.id,
    )
    return Outcome(s.go(Step.DAY, draft=draft))


async def ask_cancel(t: Turn, s: DialogState, arg: str) -> Outcome:
    del arg
    found = await t.bookings.client_booking(s.booking_id or 0, (await _client(t)).id)
    found.ensure_changeable(t.ctx.now(), t.ctx.policy)
    return Outcome(s.go(Step.CANCEL))


async def cancel(t: Turn, s: DialogState, arg: str) -> Outcome:
    del arg
    await t.bookings.cancel_by_client(s.booking_id or 0, (await _client(t)).id)
    await t.uow.commit()
    return Outcome(s.go(Step.MY, booking_id=None), texts.CANCELLED)


async def link_phone(t: Turn, s: DialogState, raw_phone: str, name: str) -> Outcome:
    """Bind this chat to the client with that phone, then continue what the phone was for."""
    existing = await t.uow.clients.by_phone(normalize_phone(raw_phone))
    name = existing.name if existing else (name or t.chat.name)
    client = await t.identity.link_messenger(t.profile.channel, t.chat.user_id, raw_phone, name)
    await t.uow.commit()
    if s.step != Step.PHONE:
        return Outcome(s, texts.PHONE_SAVED)
    if s.draft.start is None:
        return Outcome(s.go(Step.MY))
    return await place(t, s, client)


ALL_STEPS = frozenset(Step)
PAGED = frozenset({Step.BARBER, Step.SERVICE, Step.DAY, Step.TIME, Step.NEAREST, Step.MY})
GLOBAL: dict[str, Handler] = {"menu": menu, "book": book, "my": my, "info": contacts}
SCOPED: dict[str, tuple[frozenset[Step], Handler]] = {
    "back": (ALL_STEPS, back),
    "pg": (PAGED, page),
    "mode": (frozenset({Step.MODE}), mode),
    "b": (frozenset({Step.BARBER}), barber),
    "s": (frozenset({Step.SERVICE}), service),
    "d": (frozenset({Step.DAY}), day),
    "t": (frozenset({Step.TIME}), time),
    "r": (frozenset({Step.RANGE}), days),
    "p": (frozenset({Step.PART}), part),
    "n": (frozenset({Step.NEAREST}), nearest),
    "ok": (frozenset({Step.CONFIRM}), confirm),
    "phone": (frozenset({Step.MY}), ask_phone),
    "bk": (frozenset({Step.MY}), open_booking),
    "mv": (frozenset({Step.BOOKING}), move),
    "cx": (frozenset({Step.BOOKING}), ask_cancel),
    "cxy": (frozenset({Step.CANCEL}), cancel),
}
