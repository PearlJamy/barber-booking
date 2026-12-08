"""Screens of the booking path: barber, service, day, time, nearest window, confirmation."""

from barber.application.availability import NearestQuery
from barber.application.catalog import Catalog, PricedService
from barber.application.dialog import flow, texts
from barber.application.dialog.screen import Keyboard, Screen
from barber.application.dialog.state import DialogState, Draft, Mode
from barber.application.dialog.turn import Turn, nav, paged
from barber.domain.catalog import BarberLevel
from barber.domain.errors import NotFoundError

LEVELS = {
    BarberLevel.JUNIOR: "барбер",
    BarberLevel.MIDDLE: "старший барбер",
    BarberLevel.TOP: "топ-барбер",
}
NEAREST_LIMIT = 30


def _cost(item: PricedService) -> str:
    if item.price is not None:
        return texts.price(item.price)
    return texts.price_range(item.price_from, item.price_to)


def _ids(draft: Draft) -> tuple[int, int | None]:
    if draft.service_id is None:
        raise NotFoundError("Услуга не найдена")
    return draft.service_id, draft.barber_id if draft.mode != Mode.ANY else None


async def _summary(t: Turn, draft: Draft) -> str:
    service_id, barber_id = _ids(draft)
    service = await t.availability.service(service_id)
    barber = texts.ANY_BARBER
    if barber_id is not None:
        barber = (await t.availability.barbers(barber_id))[0].name
    return f"{service.name}, {barber}"


async def barber(t: Turn, s: DialogState) -> Screen:
    barbers = await t.uow.catalog.barbers()
    kb = Keyboard(s.nonce)
    buttons = [kb.scoped(b.name, "b", str(b.id)) for b in barbers]
    paged(kb, buttons, 2, page=s.page, profile=t.profile)
    lines = "\n".join(f"{b.name}, {LEVELS[b.level]}" for b in barbers)
    return Screen(f"{texts.BARBER}\n\n{lines}", nav(kb).build())


async def service(t: Turn, s: DialogState) -> Screen:
    barber_id = s.draft.barber_id if s.draft.mode == Mode.BARBER else None
    priced = await Catalog(t.uow, t.ctx, t.picker).services(barber_id)
    kb = Keyboard(s.nonce)
    buttons = [kb.scoped(p.service.name, "s", str(p.service.id)) for p in priced]
    paged(kb, buttons, 2, page=s.page, profile=t.profile)
    lines = [
        f"{p.service.name}, {texts.minutes(p.service.duration_min)}: {_cost(p)}" for p in priced
    ]
    return Screen("\n".join([texts.SERVICE, "", *lines]), nav(kb).build())


async def day(t: Turn, s: DialogState) -> Screen:
    service_id, barber_id = _ids(s.draft)
    days = [d for d, free in await t.availability.days(service_id, barber_id) if free]
    today = t.ctx.today()
    kb = Keyboard(s.nonce)
    buttons = [kb.scoped(texts.day_short(d, today), "d", flow.encode_day(d)) for d in days]
    paged(kb, buttons, 3, page=s.page, profile=t.profile)
    prompt = texts.DAY if days else texts.NO_DAYS
    return Screen(f"{await _summary(t, s.draft)}\n\n{prompt}", nav(kb).build())


async def time(t: Turn, s: DialogState) -> Screen:
    service_id, barber_id = _ids(s.draft)
    chosen = s.draft.day or t.ctx.today()
    slots = await t.availability.day_slots(service_id, chosen, barber_id)
    kb = Keyboard(s.nonce)
    buttons = [
        kb.scoped(
            texts.clock(t.ctx.local(x.period.start)),
            "t",
            flow.encode_moment(x.period.start, t.ctx.tz),
        )
        for x in slots
    ]
    paged(kb, buttons, 4, page=s.page, profile=t.profile)
    prompt = texts.TIME.format(day=texts.day_long(chosen)) if slots else texts.NO_TIME
    return Screen(f"{await _summary(t, s.draft)}\n\n{prompt}", nav(kb).build())


async def day_range(t: Turn, s: DialogState) -> Screen:
    kb = Keyboard(s.nonce)
    kb.grid([kb.scoped(label, "r", key) for key, label in flow.DAY_PRESETS.items()], 2)
    return Screen(f"{await _summary(t, s.draft)}\n\n{texts.RANGE}", nav(kb).build())


async def day_part(t: Turn, s: DialogState) -> Screen:
    kb = Keyboard(s.nonce)
    kb.grid([kb.scoped(p[0], "p", key) for key, p in flow.PART_PRESETS.items()], 2)
    return Screen(f"{await _summary(t, s.draft)}\n\n{texts.PART}", nav(kb).build())


async def nearest(t: Turn, s: DialogState) -> Screen:
    service_id, _ = _ids(s.draft)
    today = t.ctx.today()
    date_from, date_to = flow.day_range(s.draft.days or "week", today)
    _, time_from, time_to = flow.PART_PRESETS[s.draft.part or "any"]
    query = NearestQuery(service_id, date_from, date_to, time_from, time_to, limit=NEAREST_LIMIT)
    found = await t.availability.nearest(query)
    kb = Keyboard(s.nonce)
    buttons = []
    for slot in found:
        start = t.ctx.local(slot.period.start)
        label = f"{texts.day_short(start.date(), today)} {texts.clock(start)}, {slot.barber.name}"
        arg = f"{flow.encode_moment(start, t.ctx.tz)}:{slot.barber.id}"
        buttons.append(kb.scoped(label, "n", arg))
    paged(kb, buttons, 1, page=s.page, profile=t.profile)
    prompt = texts.NEAREST if found else texts.NO_NEAREST
    return Screen(f"{await _summary(t, s.draft)}\n\n{prompt}", nav(kb).build())


async def confirm(t: Turn, s: DialogState) -> Screen:
    draft = s.draft
    service_id, barber_id = _ids(draft)
    priced = {p.service.id: p for p in await Catalog(t.uow, t.ctx, t.picker).services(barber_id)}
    if service_id not in priced or draft.start is None:
        raise NotFoundError("Услуга не найдена")
    item = priced[service_id]
    barber = texts.ANY_BARBER
    if barber_id is not None:
        barber = (await t.availability.barbers(barber_id))[0].name
    fields = {
        "service": item.service.name,
        "barber": barber,
        "when": texts.when(t.ctx.local(draft.start)),
    }
    kb = Keyboard(s.nonce)
    if draft.reschedule_id is None:
        duration = texts.minutes(item.service.duration_min)
        text = texts.CONFIRM.format(**fields, duration=duration, price=_cost(item))
        kb.row(kb.scoped(texts.CONFIRM_BUTTON, "ok", primary=True))
    else:
        current = await t.bookings.client_booking(draft.reschedule_id, await _client_id(t))
        before = texts.when(t.ctx.local(current.period.start))
        text = texts.CONFIRM_MOVE.format(**fields, before=before)
        kb.row(kb.scoped(texts.MOVE_BUTTON, "ok", primary=True))
    return Screen(text, nav(kb).build())


async def _client_id(t: Turn) -> int:
    client = await t.client()
    if client is None:
        raise NotFoundError("Запись не найдена")
    return client.id
