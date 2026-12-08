"""Telegram updates -> dialog events."""

from aiogram.types import CallbackQuery, Message

from barber.application.dialog import Chat, Command, ContactShared, Event, Press, Start, TextEntered


def chat_of(message: Message) -> Chat | None:
    """Only private chats with a person take part in the dialog."""
    user = message.from_user
    if message.chat.type != "private" or user is None or user.is_bot:
        return None
    return Chat(str(message.chat.id), str(user.id), user.full_name)


def message_event(message: Message) -> Event | None:
    contact = message.contact
    if contact is not None:
        sender = message.from_user
        own = sender is not None and contact.user_id == sender.id
        return ContactShared(contact.phone_number, own=own, name=contact.first_name)
    text = (message.text or "").strip()
    if text.startswith("/"):
        name = text[1:].split(maxsplit=1)[0].split("@", 1)[0].lower() if len(text) > 1 else ""
        return Start() if name in {"start", ""} else Command(name)
    return TextEntered(text) if text else None


def callback_chat(query: CallbackQuery) -> Chat | None:
    message = query.message
    if message is None or message.chat.type != "private":
        return None
    return Chat(str(message.chat.id), str(query.from_user.id), query.from_user.full_name)


def callback_event(query: CallbackQuery) -> Press | None:
    return Press(query.data) if query.data else None
