import asyncio
from datetime import date, datetime

import pytest

from barber.application.dialog import Chat, Press, Screen, Start
from barber.application.dialog.flow import day_range
from barber.application.dialog.profile import TELEGRAM, VK
from barber.application.dialog.screen import Action, Button
from barber.application.dialog.state import DialogState, Draft, Mode, Step
from tests.fakes import TZ
from tests.unit.dialog.conftest import Bot


def test_state_round_trips_through_json_dict() -> None:
    draft = Draft(
        mode=Mode.NEAREST,
        barber_id=3,
        service_id=4,
        day=date(2026, 12, 8),
        start=datetime(2026, 12, 8, 12, 15, tzinfo=TZ),
        days="weekend",
        part="evening",
        reschedule_id=9,
    )
    state = DialogState(Step.CONFIRM, draft, page=2, booking_id=7, nonce=41)
    assert DialogState.from_dict(state.to_dict()) == state


@pytest.mark.parametrize(
    "raw",
    [
        None,
        {},
        {"v": 0, "step": "menu"},
        {"v": 1, "step": "nowhere"},
        {"v": 1},
        {"v": 1, "step": "my", "page": "x"},
    ],
)
def test_unknown_state_starts_over(raw: dict[str, object] | None) -> None:
    assert DialogState.from_dict(raw) == DialogState()


def test_draft_ignores_unknown_keys() -> None:
    assert Draft.from_dict({"mode": "any", "legacy": 1}) == Draft(mode=Mode.ANY)


def test_nonce_wraps() -> None:
    assert DialogState(nonce=999).next_nonce().nonce == 0


def test_action_codec() -> None:
    assert Action("t", "202612081200", 12).encode() == "t:202612081200@12"
    assert Action("menu").encode() == "menu"
    assert Action.decode("n:202612081200:3@5") == Action("n", "202612081200:3", 5)
    assert Action.decode("my") == Action("my")
    with pytest.raises(ValueError, match="payload too long"):
        Action("x", "й" * 40).encode()


def test_profile_limits() -> None:
    wide = Screen("x", ((Button("a", "a"),) * 6,))
    long_label = Screen("x", ((Button("a" * 41, "a"),),))
    assert TELEGRAM.fits(long_label)
    assert not VK.fits(wide)
    assert not VK.fits(long_label)


@pytest.mark.parametrize(
    ("today", "preset", "expected"),
    [
        (date(2026, 12, 7), "weekend", (date(2026, 12, 12), date(2026, 12, 13))),
        (date(2026, 12, 12), "weekend", (date(2026, 12, 12), date(2026, 12, 13))),
        (date(2026, 12, 13), "weekend", (date(2026, 12, 13), date(2026, 12, 13))),
        (date(2026, 12, 7), "today", (date(2026, 12, 7), date(2026, 12, 7))),
        (date(2026, 12, 7), "tomorrow", (date(2026, 12, 8), date(2026, 12, 8))),
        (date(2026, 12, 7), "week", (date(2026, 12, 7), date(2026, 12, 13))),
    ],
)
def test_day_presets(today: date, preset: str, expected: tuple[date, date]) -> None:
    assert day_range(preset, today) == expected


def test_unknown_day_preset() -> None:
    with pytest.raises(KeyError):
        day_range("someday", date(2026, 12, 7))


async def test_runner_serialises_one_chat_and_drops_idle_locks(tg: Bot) -> None:
    runner = tg.runner
    await runner.process(tg.chat, Start())
    payload = tg.states.states["telegram", "100"]["nonce"]
    book = Press(f"mode:barber@{payload}")
    first, second = await asyncio.gather(
        runner.process(tg.chat, Press("book")), runner.process(tg.chat, book)
    )
    assert first.text == "Как записаться?"
    assert second.text.startswith("Эти кнопки устарели.")
    other = await runner.process(Chat("200", "200"), Start())
    assert other.text.startswith("БарберПлюс")
    assert runner._locks == {}  # noqa: SLF001 - lock bookkeeping is the point of the test
