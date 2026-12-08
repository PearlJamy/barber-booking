"""The step graph: where «Назад» leads, where an error sends the chat, payload argument codecs."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from barber.application.dialog.state import DialogState, Draft, Mode, Step
from barber.domain.errors import (
    ChangeWindowClosedError,
    DomainError,
    InvalidTransitionError,
    NoFreeBarberError,
    NotFoundError,
    OutsideScheduleError,
    SlotTakenError,
    TooLateError,
)

DAY_FORMAT = "%Y%m%d"
MOMENT_FORMAT = "%Y%m%d%H%M"
SATURDAY = 5
WEEK = 7

DAY_PRESETS = {
    "today": "Сегодня",
    "tomorrow": "Завтра",
    "weekend": "Выходные",
    "week": "Ближайшие 7 дней",
}
PART_PRESETS: dict[str, tuple[str, time | None, time | None]] = {
    "morning": ("Утро, до 13:00", None, time(13)),
    "day": ("День, 13–17", time(13), time(17)),
    "evening": ("Вечер, после 17:00", time(17), None),
    "any": ("Любое время", None, None),
}
SLOT_ERRORS = (SlotTakenError, NoFreeBarberError, OutsideScheduleError, TooLateError)
CHANGE_ERRORS = (ChangeWindowClosedError, InvalidTransitionError)


def encode_day(day: date) -> str:
    return day.strftime(DAY_FORMAT)


def decode_day(arg: str) -> date:
    return date.fromisoformat(arg)


def encode_moment(moment: datetime, tz: ZoneInfo) -> str:
    return moment.astimezone(tz).strftime(MOMENT_FORMAT)


def decode_moment(arg: str, tz: ZoneInfo) -> datetime:
    """Shop-local wall time: `YYYYMMDDHHMM`."""
    if len(arg) != len("YYYYMMDDHHMM"):
        raise ValueError(arg)
    return datetime.fromisoformat(f"{arg[:8]}T{arg[8:]}").replace(tzinfo=tz)


def day_range(preset: str, today: date) -> tuple[date, date]:
    if preset == "today":
        return today, today
    if preset == "tomorrow":
        return today + timedelta(days=1), today + timedelta(days=1)
    if preset == "weekend":
        saturday = today + timedelta(days=(SATURDAY - today.weekday()) % WEEK)
        if today.weekday() > SATURDAY:
            saturday = today - timedelta(days=1)
        return max(saturday, today), saturday + timedelta(days=1)
    if preset == "week":
        return today, today + timedelta(days=WEEK - 1)
    raise KeyError(preset)


def slot_step(draft: Draft) -> Step:
    return Step.NEAREST if draft.mode == Mode.NEAREST else Step.TIME


FIXED_BACK = {
    Step.BARBER: Step.MODE,
    Step.TIME: Step.DAY,
    Step.RANGE: Step.SERVICE,
    Step.PART: Step.RANGE,
    Step.NEAREST: Step.PART,
    Step.BOOKING: Step.MY,
    Step.CANCEL: Step.BOOKING,
}


def back(state: DialogState) -> DialogState:
    draft = state.draft
    depends = {
        Step.SERVICE: Step.BARBER if draft.mode == Mode.BARBER else Step.MODE,
        Step.DAY: Step.BOOKING if draft.reschedule_id else Step.SERVICE,
        Step.CONFIRM: slot_step(draft),
        Step.PHONE: Step.CONFIRM if draft.start else Step.MY,
    }
    target = FIXED_BACK.get(state.step) or depends.get(state.step)
    if target is None:
        return state.go(Step.MENU, draft=Draft())
    return state.go(target)


def recover(state: DialogState, error: DomainError) -> DialogState:
    """Where to continue after a rule says no: always a step the person can act on."""
    if isinstance(error, SLOT_ERRORS):
        return state.go(slot_step(state.draft)).with_draft(start=None)
    if isinstance(error, CHANGE_ERRORS):
        booking_id = state.draft.reschedule_id or state.booking_id
        return state.go(Step.BOOKING, booking_id=booking_id, draft=Draft())
    if isinstance(error, NotFoundError):
        return state.go(Step.MENU, draft=Draft(), booking_id=None)
    return state
