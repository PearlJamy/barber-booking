from typing import Any

import pytest
from aiogram import Bot, Dispatcher
from aiogram.types import CallbackQuery, Message, Update

from barber.application.dialog import Button, Command, ContactShared, Press, Screen, Start
from barber.application.dialog.events import TextEntered
from barber.application.dialog.profile import TELEGRAM
from barber.entrypoints.bots.telegram.app import build_router
from barber.entrypoints.bots.telegram.parse import (
    callback_chat,
    callback_event,
    chat_of,
    message_event,
)
from barber.infrastructure.messengers.telegram import (
    CONTACT_HINT,
    TelegramScreens,
    contact_markup,
    inline_markup,
)
from tests.unit.bots.conftest import make_runner
from tests.unit.bots.telegram_session import USER, RecordingSession

TOKEN = "42:TEST"
PRIVATE = {"id": 7, "type": "private"}


def message(**fields: Any) -> Message:
    return Message.model_validate(
        {"message_id": 1, "date": 1, "chat": PRIVATE, "from": USER, **fields}
    )


def query(data: str | None, chat: dict[str, Any] = PRIVATE) -> CallbackQuery:
    source = {"message_id": 5, "date": 1, "chat": chat, "text": "old"}
    return CallbackQuery.model_validate(
        {"id": "q1", "from": USER, "chat_instance": "c", "data": data, "message": source}
    )


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"text": "/start"}, Start()),
        ({"text": "/start@barber_book_app ref"}, Start()),
        ({"text": "/"}, Start()),
        ({"text": "/My"}, Command("my")),
        ({"text": "  привет "}, TextEntered("привет")),
        ({"text": "   "}, None),
        ({"sticker": None}, None),
    ],
)
def test_message_events(fields: dict[str, Any], expected: object) -> None:
    assert message_event(message(**fields)) == expected


def test_contact_must_belong_to_sender() -> None:
    own = {"phone_number": "+79161234567", "first_name": "Иван", "user_id": 7}
    foreign = {**own, "user_id": 8}
    assert message_event(message(contact=own)) == ContactShared(
        "+79161234567", own=True, name="Иван"
    )
    assert message_event(message(contact=foreign)) == ContactShared(
        "+79161234567", own=False, name="Иван"
    )


def test_only_private_chats_with_people() -> None:
    chat = chat_of(message(text="hi"))
    assert chat is not None
    assert (chat.chat_id, chat.user_id, chat.name) == ("7", "7", "Иван Петров")
    group = Message.model_validate(
        {"message_id": 1, "date": 1, "chat": {"id": -5, "type": "group"}, "from": USER}
    )
    assert chat_of(group) is None
    assert callback_chat(query("menu", {"id": -5, "type": "group"})) is None


def test_callback_parsing() -> None:
    assert callback_event(query("menu")) == Press("menu")
    assert callback_event(query(None)) is None
    chat = callback_chat(query("menu"))
    assert chat is not None
    assert chat.user_id == "7"


def test_inline_keyboard_rendering() -> None:
    screen = Screen("x", ((Button("А", "a"), Button("Б", "b@1")), (Button("В", "menu"),)))
    markup = inline_markup(screen)
    assert markup is not None
    assert [[(b.text, b.callback_data) for b in row] for row in markup.inline_keyboard] == [
        [("А", "a"), ("Б", "b@1")],
        [("В", "menu")],
    ]
    assert inline_markup(Screen("x")) is None
    button = contact_markup().keyboard[0][0]
    assert button.request_contact
    assert button.text == "Поделиться контактом"
    assert contact_markup().input_field_placeholder == "+7 916 123-45-67"


async def _feed(session: RecordingSession, dispatcher: Dispatcher, update: dict[str, Any]) -> None:
    bot = Bot(TOKEN, session=session)
    await dispatcher.feed_update(bot, Update.model_validate({"update_id": 1, **update}))


def _dispatcher(session: RecordingSession) -> Dispatcher:
    runner, _ = make_runner(TELEGRAM)
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(runner, TelegramScreens(Bot(TOKEN, session=session))))
    return dispatcher


async def test_start_sends_menu_with_inline_keyboard() -> None:
    session = RecordingSession()
    dispatcher = _dispatcher(session)
    raw = {"message_id": 1, "date": 1, "chat": PRIVATE, "from": USER, "text": "/start"}
    await _feed(session, dispatcher, {"message": raw})
    (sent,) = session.of("SendMessage")
    assert sent.text.startswith("БарберПлюс")  # type: ignore[attr-defined]
    keyboard = sent.reply_markup.inline_keyboard  # type: ignore[attr-defined]
    assert keyboard[0][0].callback_data == "book"


async def test_button_edits_its_message_and_answers() -> None:
    session = RecordingSession()
    dispatcher = _dispatcher(session)
    source = {"message_id": 5, "date": 1, "chat": PRIVATE, "text": "old"}
    callback = {"id": "q", "from": USER, "chat_instance": "c", "data": "book", "message": source}
    await _feed(session, dispatcher, {"callback_query": callback})
    (edit,) = session.of("EditMessageText")
    assert (edit.message_id, edit.text) == (5, "Как записаться?")  # type: ignore[attr-defined]
    assert len(session.of("AnswerCallbackQuery")) == 1


async def test_button_without_message_is_only_answered() -> None:
    session = RecordingSession()
    dispatcher = _dispatcher(session)
    callback = {"id": "q", "from": USER, "chat_instance": "c", "data": "book"}
    await _feed(session, dispatcher, {"callback_query": callback})
    assert [type(c).__name__ for c in session.calls] == ["AnswerCallbackQuery"]


async def test_ignored_messages_send_nothing() -> None:
    session = RecordingSession()
    dispatcher = _dispatcher(session)
    raw = {"message_id": 1, "date": 1, "chat": PRIVATE, "from": USER, "text": "  "}
    await _feed(session, dispatcher, {"message": raw})
    assert session.calls == []


async def test_contact_request_and_keyboard_removal() -> None:
    session = RecordingSession()
    screens = TelegramScreens(Bot(TOKEN, session=session))
    await screens.send(7, Screen("Нужен номер", request_contact=True))
    names = [type(c).__name__ for c in session.calls]
    assert names == ["SendMessage", "SendMessage"]
    assert session.calls[1].text == CONTACT_HINT  # type: ignore[attr-defined]
    session.calls.clear()
    await screens.edit(7, 5, Screen("Готово", remove_keyboard=True))
    names = [type(c).__name__ for c in session.calls]
    assert names == ["SendMessage", "DeleteMessage", "EditMessageText"]


async def test_unchanged_message_is_left_alone() -> None:
    session = RecordingSession()
    session.errors["EditMessageText"] = "Bad Request: message is not modified"
    await TelegramScreens(Bot(TOKEN, session=session)).edit(7, 5, Screen("Тот же"))
    assert session.of("SendMessage") == []


async def test_uneditable_message_is_replaced_by_a_new_one() -> None:
    session = RecordingSession()
    session.errors["EditMessageText"] = "Bad Request: message to edit not found"
    await TelegramScreens(Bot(TOKEN, session=session)).edit(7, 5, Screen("Новое"))
    assert len(session.of("SendMessage")) == 1
