import json
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qsl

import httpx2 as httpx
import pytest

from barber.application.dialog import Button, Command, Press, Screen, Start, TextEntered
from barber.application.dialog.profile import VK
from barber.entrypoints.bots.vk.app import VkBot
from barber.entrypoints.bots.vk.parse import ButtonEvent, Incoming, parse_update
from barber.infrastructure.messengers.vk import (
    LongPoll,
    LongPollExpiredError,
    VkApi,
    VkError,
    keyboard,
)
from tests.unit.bots.conftest import make_runner

Handler = Callable[[httpx.Request], httpx.Response]


class FakeVk:
    """Answers VK API methods and records every call as (method, form fields)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, str]]] = []
        self.failing: set[str] = set()
        self.poll: dict[str, Any] = {"ts": "2", "updates": []}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.host == "lp.vk.com":
            self.calls.append(("poll", dict(request.url.params)))
            return httpx.Response(200, json=self.poll)
        method = request.url.path.removeprefix("/method/")
        fields = dict(parse_qsl(request.content.decode()))
        self.calls.append((method, fields))
        if method in self.failing:
            return httpx.Response(200, json={"error": {"error_code": 909, "error_msg": "no"}})
        responses: dict[str, object] = {
            "groups.getLongPollServer": {"server": "https://lp.vk.com/wh1", "key": "k", "ts": "1"},
            "users.get": [{"id": 7, "first_name": "Иван", "last_name": "Петров"}],
        }
        return httpx.Response(200, json={"response": responses.get(method, 1)})

    def methods(self) -> list[str]:
        return [m for m, _ in self.calls]

    def last(self, method: str) -> dict[str, str]:
        return next(f for m, f in reversed(self.calls) if m == method)


@pytest.fixture
def vk() -> FakeVk:
    return FakeVk()


@pytest.fixture
async def api(vk: FakeVk) -> VkApi:
    return VkApi("token", httpx.AsyncClient(transport=httpx.MockTransport(vk)))


def new_message(text: str = "", payload: str | None = None, peer: int = 7) -> dict[str, Any]:
    message: dict[str, Any] = {"peer_id": peer, "from_id": 7, "text": text}
    if payload is not None:
        message["payload"] = payload
    return {"type": "message_new", "object": {"message": message, "client_info": {}}}


def button(payload: object, peer: int = 7) -> dict[str, Any]:
    obj = {
        "user_id": 7,
        "peer_id": peer,
        "event_id": "ev1",
        "payload": payload,
        "conversation_message_id": 33,
    }
    return {"type": "message_event", "object": obj}


@pytest.mark.parametrize(
    ("update", "event"),
    [
        (new_message("Начать"), Start()),
        (new_message("", '{"command":"start"}'), Start()),
        (new_message("/my"), Command("my")),
        (new_message("+7 916 123-45-67"), TextEntered("+7 916 123-45-67")),
        (new_message("Записаться", '{"p":"book"}'), Press("book")),
        (new_message("x", "not json"), TextEntered("x")),
    ],
)
def test_message_new(update: dict[str, Any], event: object) -> None:
    assert parse_update(update) == Incoming(7, 7, event)  # type: ignore[arg-type]


def test_button_event() -> None:
    parsed = parse_update(button({"p": "mode:any@3"}))
    assert parsed == Incoming(7, 7, Press("mode:any@3"), ButtonEvent("ev1", 33))
    assert parse_update(button('{"p":"menu"}')) is not None


def test_new_account_with_a_large_user_id() -> None:
    user = 200_010_623_563  # ids of new VK accounts are above 2e9
    update = new_message("Начать", peer=user)
    update["object"]["message"]["from_id"] = user
    assert parse_update(update) == Incoming(user, user, Start())


@pytest.mark.parametrize(
    "update",
    [
        new_message(""),
        new_message("hi", peer=2_000_000_001),
        button({"x": 1}),
        button({"p": "menu"}, peer=8),
        {"type": "group_join", "object": {}},
    ],
)
def test_ignored_updates(update: dict[str, Any]) -> None:
    assert parse_update(update) is None


def test_keyboard_json() -> None:
    screen = Screen("x", ((Button("Да", "cxy@1", primary=True), Button("Нет", "back@1")),))
    rows = json.loads(keyboard(screen))
    assert rows["inline"] is True
    yes, no = rows["buttons"][0]
    assert yes == {
        "action": {"type": "callback", "label": "Да", "payload": '{"p":"cxy@1"}'},
        "color": "primary",
    }
    assert no["color"] == "secondary"


async def test_send_and_edit_requests(vk: FakeVk, api: VkApi) -> None:
    await api.send(7, Screen("Привет", ((Button("А", "a"),),)))
    sent = vk.last("messages.send")
    assert (sent["peer_id"], sent["message"], sent["v"]) == ("7", "Привет", "5.199")
    assert json.loads(sent["keyboard"])["buttons"][0][0]["action"]["label"] == "А"
    await api.send(7, Screen("Без кнопок"))
    assert "keyboard" not in vk.last("messages.send")
    await api.edit(7, 33, Screen("Новое"))
    edit = vk.last("messages.edit")
    assert (edit["conversation_message_id"], json.loads(edit["keyboard"])["buttons"]) == ("33", [])


async def test_event_answer_shows_snackbar(vk: FakeVk, api: VkApi) -> None:
    await api.answer_event("ev1", 7, 7, "Запись отменена.")
    data = json.loads(vk.last("messages.sendMessageEventAnswer")["event_data"])
    assert data == {"type": "show_snackbar", "text": "Запись отменена."}
    await api.answer_event("ev2", 7, 7, None)
    assert "event_data" not in vk.last("messages.sendMessageEventAnswer")


async def test_api_errors_raise(vk: FakeVk, api: VkApi) -> None:
    vk.failing.add("messages.send")
    with pytest.raises(VkError, match="909"):
        await api.send(7, Screen("x"))


async def test_long_poll_cycle(vk: FakeVk, api: VkApi) -> None:
    lp = await api.long_poll(1)
    assert lp == LongPoll("https://lp.vk.com/wh1", "k", "1")
    vk.poll = {"ts": "5", "updates": [new_message("hi")]}
    updates, lp = await api.poll(lp)
    assert (len(updates), lp.ts) == (1, "5")
    assert vk.last("poll") == {"act": "a_check", "key": "k", "ts": "1", "wait": "25"}
    vk.poll = {"failed": 1, "ts": "9"}
    assert await api.poll(lp) == ([], LongPoll("https://lp.vk.com/wh1", "k", "9"))
    vk.poll = {"failed": 2}
    with pytest.raises(LongPollExpiredError):
        await api.poll(lp)


async def test_user_name(vk: FakeVk, api: VkApi) -> None:
    assert await api.user_name(7) == "Иван Петров"
    vk.failing.add("users.get")
    with pytest.raises(VkError):
        await api.user_name(7)


async def test_bot_answers_message_with_new_message(vk: FakeVk, api: VkApi) -> None:
    runner, _ = make_runner(VK)
    bot = VkBot(api, runner)
    await bot.handle(new_message("Начать"))
    await bot.handle(new_message("Начать"))
    assert vk.methods() == ["users.get", "messages.send", "messages.send"]
    assert vk.last("messages.send")["message"].startswith("БарберПлюс")


async def test_bot_edits_message_of_pressed_button(vk: FakeVk, api: VkApi) -> None:
    runner, _ = make_runner(VK)
    bot = VkBot(api, runner)
    await bot.handle(button({"p": "book"}))
    assert vk.methods() == ["messages.sendMessageEventAnswer", "messages.edit"]
    assert vk.last("messages.edit")["message"] == "Как записаться?"
    vk.failing.add("messages.edit")
    await bot.handle(button({"p": "menu"}))
    assert vk.methods()[-1] == "messages.send"


async def test_unknown_name_does_not_block_the_dialog(vk: FakeVk, api: VkApi) -> None:
    vk.failing.add("users.get")
    bot = VkBot(api, make_runner(VK)[0])
    await bot.handle(new_message("Начать"))
    await bot.handle({"type": "wall_post_new", "object": {}})
    assert vk.methods() == ["users.get", "messages.send"]


async def test_poll_once_dispatches_and_recovers(vk: FakeVk, api: VkApi) -> None:
    bot = VkBot(api, make_runner(VK)[0])
    vk.poll = {"ts": "2", "updates": [new_message("Начать"), new_message("", peer=8)]}
    lp = await bot.poll_once(1, None)
    await bot.background.drain()
    assert lp is not None
    assert vk.methods().count("messages.send") == 1
    vk.poll = {"failed": 3}
    assert await bot.poll_once(1, lp) is None


async def test_poll_once_survives_network_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    slept: list[float] = []

    async def no_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr("barber.entrypoints.bots.vk.app.asyncio.sleep", no_sleep)
    api = VkApi("t", httpx.AsyncClient(transport=httpx.MockTransport(broken)))
    assert await VkBot(api, make_runner(VK)[0]).poll_once(1, None) is None
    assert slept == [3.0]


async def test_failed_update_is_logged_not_raised(
    vk: FakeVk, api: VkApi, caplog: pytest.LogCaptureFixture
) -> None:
    vk.failing.add("messages.send")
    vk.failing.add("users.get")
    bot = VkBot(api, make_runner(VK)[0])
    bot.background.dispatch(new_message("Начать"))
    await bot.background.drain()
    assert "update failed" in caplog.text
