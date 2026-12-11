import asyncio
import logging
import signal
from datetime import datetime, timedelta

import httpx2 as httpx
import pytest
from pydantic import SecretStr

from barber.application.dialog.reminder import reminder_screen
from barber.application.ports import Reminder
from barber.domain.booking import Booking, Channel
from barber.domain.catalog import Barber, BarberLevel, Service
from barber.domain.clients import Client
from barber.domain.time_range import TimeRange
from barber.entrypoints.bots.max.__main__ import main as max_main
from barber.entrypoints.bots.telegram.__main__ import main as telegram_main
from barber.entrypoints.bots.vk.__main__ import main as vk_main
from barber.entrypoints.bots.vk.app import serve as vk_serve
from barber.infrastructure import bots
from barber.infrastructure.messengers.max import MaxNotifier
from barber.infrastructure.messengers.telegram import TelegramNotifier
from barber.infrastructure.messengers.vk import VkNotifier
from barber.infrastructure.notifiers import build_notifiers
from barber.infrastructure.settings import Settings, get_settings
from tests.fakes import TZ
from tests.unit.bots.telegram_session import RecordingSession
from tests.unit.dialog.conftest import SHOP

START = datetime(2026, 12, 8, 12, 0, tzinfo=TZ)


def reminder(kind: str) -> Reminder:
    booking = Booking(1, 2, 3, 4, TimeRange(START, START + timedelta(hours=1)), 2900, Channel.VK)
    barber = Barber(2, "artem", "Артём Соколов", BarberLevel.TOP)
    service = Service(3, "haircut", "Мужская стрижка", 60, 1800)
    return Reminder(Client(4, "Иван", "+79161234567"), booking, barber, service, kind)


@pytest.mark.parametrize(
    ("kind", "lead"),
    [
        ("reminder_24h", "Напоминаем: завтра запись в БарберПлюс."),
        ("reminder_2h", "Через 2 часа запись в БарберПлюс."),
        ("other", "Напоминаем о записи в БарберПлюс."),
    ],
)
def test_reminder_text(kind: str, lead: str) -> None:
    screen = reminder_screen(reminder(kind), TZ, SHOP)
    assert screen.text == (
        f"{lead}\n\nМужская стрижка, Артём Соколов\nвт, 8 декабря, 12:00\n"
        "Москва, ул. Покровка, 17, м. Чистые пруды"
    )
    assert [(b.label, b.payload) for b in screen.buttons] == [("Мои записи", "my")]


def test_notifiers_only_for_configured_channels() -> None:
    assert build_notifiers(Settings()) == {}
    settings = Settings(
        telegram_bot_token=SecretStr("1:x"),
        vk_bot_token=SecretStr("vk"),
        max_bot_token=SecretStr("mx"),
    )
    assert set(build_notifiers(settings)) == {Channel.TELEGRAM, Channel.VK, Channel.MAX}


async def test_telegram_notifier_sends_to_chat() -> None:
    session = RecordingSession()
    await TelegramNotifier("1:x", TZ, SHOP, session).notify("7", reminder("reminder_2h"))
    (sent,) = session.of("SendMessage")
    assert sent.chat_id == 7  # type: ignore[attr-defined]
    assert sent.reply_markup.inline_keyboard[0][0].callback_data == "my"  # type: ignore[attr-defined]


async def test_http_notifiers_send_to_user() -> None:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body: dict[str, object] = {"response": 1} if request.url.host == "api.vk.com" else {}
        return httpx.Response(200, json=body)

    transport = httpx.MockTransport(record)
    await VkNotifier("vk", TZ, SHOP, transport).notify("7", reminder("reminder_2h"))
    await MaxNotifier("mx", TZ, SHOP, transport).notify("8", reminder("reminder_2h"))
    assert seen[0].url.path == "/method/messages.send"
    assert b"peer_id=7" in seen[0].content
    assert (seen[1].url.path, seen[1].url.params["user_id"]) == ("/messages", "8")


@pytest.mark.parametrize(
    ("main", "name"), [(telegram_main, "Telegram"), (vk_main, "VK"), (max_main, "Max")]
)
def test_bot_without_token_idles_quietly(
    main: object, name: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    for var in ("TELEGRAM_BOT_TOKEN", "VK_BOT_TOKEN", "MAX_BOT_TOKEN"):
        monkeypatch.delenv(f"BARBER_{var}", raising=False)
    parked: list[bool] = []

    async def park() -> None:
        parked.append(True)

    monkeypatch.setattr(bots, "park", park)
    get_settings.cache_clear()
    caplog.set_level(logging.INFO)
    assert callable(main)
    main()
    get_settings.cache_clear()
    assert f"{name} bot is off" in caplog.text
    assert parked == [True]


def test_bot_with_token_is_served(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BARBER_VK_BOT_TOKEN", "vk-secret")
    get_settings.cache_clear()
    served: list[str] = []

    async def serve(settings: Settings, token: str) -> None:
        del settings
        served.append(token)

    bots.run_bot("VK", lambda s: s.vk_bot_token, serve)
    get_settings.cache_clear()
    assert served == ["vk-secret"]


async def test_vk_needs_group_id(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    parked: list[bool] = []

    async def park() -> None:
        parked.append(True)

    monkeypatch.setattr("barber.entrypoints.bots.vk.app.park", park)
    caplog.set_level(logging.INFO)
    await vk_serve(Settings(vk_group_id=None), "token")
    assert "BARBER_VK_GROUP_ID" in caplog.text
    assert parked == [True]


async def test_park_waits_until_cancelled() -> None:
    task = asyncio.create_task(bots.park())
    await asyncio.sleep(0)
    assert not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_until_stopped_turns_sigterm_into_clean_exit(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    started = asyncio.Event()

    async def forever() -> None:
        started.set()
        await asyncio.Event().wait()

    task = asyncio.create_task(bots.until_stopped(forever()))
    await started.wait()
    signal.raise_signal(signal.SIGTERM)
    await task
    assert "stopped" in caplog.text
