"""Contract tests against the documented Max Bot API (dev.max.ru/docs-api)."""

import hashlib
import hmac
import json
from typing import Any

import httpx2 as httpx
import pytest

from barber.application.dialog import Button, Command, ContactShared, Press, Screen, Start
from barber.application.dialog.events import TextEntered
from barber.application.dialog.profile import MAX
from barber.entrypoints.bots.max.app import MaxBot
from barber.entrypoints.bots.max.parse import Incoming, parse_update
from barber.infrastructure.messengers.max import (
    MaxApi,
    MaxError,
    contact_is_genuine,
    keyboard,
    vcf_phone,
)
from tests.unit.bots.conftest import make_runner

TOKEN = "max-test-token"
USER = {"user_id": 7, "first_name": "Иван", "last_name": "Петров", "is_bot": False}
VCF = "BEGIN:VCARD\r\nVERSION:3.0\r\nTEL;TYPE=cell:79161234567\r\nFN:Иван\r\nEND:VCARD"


def signed(vcf: str = VCF) -> str:
    return hmac.new(TOKEN.encode(), vcf.encode(), hashlib.sha256).hexdigest()


class FakeMax:
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.updates: dict[str, Any] = {"updates": [], "marker": 11}
        self.reply: httpx.Response | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.reply is not None:
            return self.reply
        if request.url.path == "/updates":
            return httpx.Response(200, json=self.updates)
        if request.url.path == "/me":
            return httpx.Response(200, json={"user_id": 1, "username": "barber_bot"})
        return httpx.Response(200, json={"success": True})

    def body(self, index: int = -1) -> Any:
        return json.loads(self.requests[index].content)


@pytest.fixture
def server() -> FakeMax:
    return FakeMax()


@pytest.fixture
def api(server: FakeMax) -> MaxApi:
    return MaxApi(TOKEN, httpx.AsyncClient(transport=httpx.MockTransport(server)))


def created(
    text: str = "", attachments: list[Any] | None = None, chat_type: str = "dialog"
) -> dict[str, Any]:
    body = {"mid": "m1", "seq": 1, "text": text, "attachments": attachments}
    message = {"sender": USER, "recipient": {"chat_id": 70, "chat_type": chat_type}, "body": body}
    return {"update_type": "message_created", "timestamp": 1, "message": message}


def contact(vcf: str = VCF, digest: str | None = None, owner: int = 7) -> dict[str, Any]:
    payload = {"vcf_info": vcf, "hash": digest or signed(vcf), "max_info": {"user_id": owner}}
    return {"type": "contact", "payload": payload}


def callback(payload: object = "book") -> dict[str, Any]:
    cb = {"timestamp": 1, "callback_id": "cb1", "payload": payload, "user": USER}
    return {"update_type": "message_callback", "timestamp": 1, "callback": cb, "message": None}


@pytest.mark.parametrize(
    ("update", "event"),
    [
        ({"update_type": "bot_started", "chat_id": 70, "user": USER}, Start()),
        (created("/start"), Start()),
        (created("/my"), Command("my")),
        (created("привет"), TextEntered("привет")),
        (callback(), Press("book")),
        (
            created(attachments=[{"type": "image"}, contact()]),
            ContactShared("79161234567", own=True),
        ),
        (created(attachments=[contact(owner=8)]), ContactShared("79161234567", own=False)),
        (created(attachments=[contact(digest="00")]), ContactShared("79161234567", own=False)),
    ],
)
def test_updates_become_events(update: dict[str, Any], event: object) -> None:
    parsed = parse_update(update, TOKEN)
    assert parsed is not None
    assert parsed.event == event
    assert (parsed.chat.chat_id, parsed.chat.user_id, parsed.chat.name) == ("7", "7", "Иван Петров")


def test_callback_keeps_its_id() -> None:
    assert parse_update(callback("menu"), TOKEN) == Incoming(7, "Иван Петров", Press("menu"), "cb1")


@pytest.mark.parametrize(
    "update",
    [
        created("hi", chat_type="chat"),
        created(""),
        created(attachments=[contact(vcf="BEGIN:VCARD\r\nEND:VCARD")]),
        callback(None),
        {"update_type": "bot_started", "chat_id": 1},
        {"update_type": "message_removed"},
    ],
)
def test_ignored_updates(update: dict[str, Any]) -> None:
    assert parse_update(update, TOKEN) is None


def test_contact_signature() -> None:
    escaped = VCF.replace("\r\n", "\\r\\n")
    assert contact_is_genuine(TOKEN, VCF, signed())
    assert contact_is_genuine(TOKEN, escaped, signed())
    assert not contact_is_genuine(TOKEN, VCF, "")
    assert not contact_is_genuine("other", VCF, signed())
    assert vcf_phone("TEL:+7 916 123-45-67") == "+7 916 123-45-67"
    assert vcf_phone("FN:Иван") is None


def test_keyboard_attachment() -> None:
    screen = Screen(
        "x", ((Button("Да", "ok@1", primary=True), Button("Нет", "back@1")),), request_contact=True
    )
    (attachment,) = keyboard(screen)
    assert attachment["type"] == "inline_keyboard"
    assert attachment["payload"]["buttons"] == [
        [{"type": "request_contact", "text": "Поделиться контактом"}],
        [
            {"type": "callback", "text": "Да", "payload": "ok@1", "intent": "positive"},
            {"type": "callback", "text": "Нет", "payload": "back@1", "intent": "default"},
        ],
    ]
    assert keyboard(Screen("x")) == []


async def test_send_message_contract(server: FakeMax, api: MaxApi) -> None:
    await api.send(7, Screen("Привет", ((Button("А", "a"),),)))
    request = server.requests[-1]
    assert (request.method, request.url.path, request.url.params["user_id"]) == (
        "POST",
        "/messages",
        "7",
    )
    assert request.url.host == "platform-api2.max.ru"
    assert request.headers["Authorization"] == TOKEN
    assert "access_token" not in request.url.params
    assert server.body()["text"] == "Привет"
    assert server.body()["attachments"][0]["payload"]["buttons"][0][0]["payload"] == "a"


async def test_answer_contract(server: FakeMax, api: MaxApi) -> None:
    await api.answer("cb1", Screen("Новое", toast="Готово"))
    request = server.requests[-1]
    assert (request.url.path, request.url.params["callback_id"]) == ("/answers", "cb1")
    assert server.body() == {
        "message": {"text": "Новое", "attachments": []},
        "notification": "Готово",
    }
    await api.answer("cb2", Screen("Без уведомления"))
    assert "notification" not in server.body()


async def test_long_polling_contract(server: FakeMax, api: MaxApi) -> None:
    server.updates = {"updates": [callback()], "marker": 12}
    updates, marker = await api.updates(None)
    assert (len(updates), marker) == (1, 12)
    params = server.requests[-1].url.params
    assert params["types"] == "bot_started,message_created,message_callback"
    assert params["timeout"] == "30"
    assert "marker" not in params
    await api.updates(12)
    assert server.requests[-1].url.params["marker"] == "12"


async def test_commands_and_me(server: FakeMax, api: MaxApi) -> None:
    assert (await api.me())["username"] == "barber_bot"
    await api.set_commands([("start", "Главное меню")])
    assert server.requests[-1].method == "PATCH"
    assert server.body() == {"commands": [{"name": "start", "description": "Главное меню"}]}


@pytest.mark.parametrize(
    "reply",
    [
        httpx.Response(401, json={"code": "verify.token", "message": "Invalid access_token"}),
        httpx.Response(200, json={"success": False, "code": "not.found", "message": "no"}),
        httpx.Response(500),
    ],
)
async def test_errors_raise(server: FakeMax, api: MaxApi, reply: httpx.Response) -> None:
    server.reply = reply
    with pytest.raises(MaxError):
        await api.send(7, Screen("x"))


async def test_bot_replies_and_edits(server: FakeMax, api: MaxApi) -> None:
    bot = MaxBot(api, make_runner(MAX)[0])
    await bot.handle({"update_type": "bot_started", "chat_id": 70, "user": USER})
    assert server.requests[-1].url.path == "/messages"
    assert server.body()["text"].startswith("БарберПлюс")
    await bot.handle(callback("book"))
    assert server.requests[-1].url.path == "/answers"
    assert server.body()["message"]["text"] == "Как записаться?"
    await bot.handle({"update_type": "message_removed"})
    assert len(server.requests) == 2


async def test_contact_links_the_chat(server: FakeMax, api: MaxApi) -> None:
    runner, store = make_runner(MAX)
    bot = MaxBot(api, runner)
    await bot.handle(created("/my"))
    link = server.body()["attachments"][0]["payload"]["buttons"][0][0]
    assert link["text"] == "Указать телефон"
    await bot.handle(callback(link["payload"]))
    buttons = server.body()["message"]["attachments"][0]["payload"]["buttons"]
    assert buttons[0][0]["type"] == "request_contact"
    await bot.handle(created(attachments=[contact()]))
    assert server.body()["text"] == "Предстоящих записей нет."
    assert store.accounts


async def test_poll_once(server: FakeMax, api: MaxApi, monkeypatch: pytest.MonkeyPatch) -> None:
    bot = MaxBot(api, make_runner(MAX)[0])
    server.updates = {"updates": [created("/start")], "marker": 5}
    assert await bot.poll_once(None) == 5
    await bot.background.drain()
    assert server.requests[-1].url.path == "/messages"

    async def no_sleep(seconds: float) -> None:
        del seconds

    monkeypatch.setattr("barber.entrypoints.bots.max.app.asyncio.sleep", no_sleep)
    server.reply = httpx.Response(500)
    assert await bot.poll_once(5) == 5
