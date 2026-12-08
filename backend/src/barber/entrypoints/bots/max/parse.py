"""Max updates -> dialog events. Only dialogs (one-to-one chats) with people are served."""

from dataclasses import dataclass
from typing import Any

from barber.application.dialog import Chat, Command, ContactShared, Event, Press, Start, TextEntered
from barber.infrastructure.messengers.max import contact_is_genuine, vcf_phone

Json = dict[str, Any]


@dataclass(frozen=True, slots=True)
class Incoming:
    user_id: int
    name: str
    event: Event
    callback_id: str | None = None

    @property
    def chat(self) -> Chat:
        return Chat(str(self.user_id), str(self.user_id), self.name)


def _name(user: Json) -> str:
    full = f"{user.get('first_name') or ''} {user.get('last_name') or ''}".strip()
    return full or str(user.get("name") or "")


def _contact(attachments: list[Json], sender_id: int, token: str) -> ContactShared | None:
    for item in attachments:
        if item.get("type") != "contact":
            continue
        payload = item.get("payload") or {}
        vcf = str(payload.get("vcf_info") or "")
        phone = vcf_phone(vcf)
        if phone is None:
            return None
        owner = (payload.get("max_info") or {}).get("user_id")
        genuine = contact_is_genuine(token, vcf, str(payload.get("hash") or ""))
        return ContactShared(phone, own=genuine and owner == sender_id)
    return None


def _text_event(text: str) -> Event | None:
    if text.startswith("/") and len(text) > 1:
        name = text[1:].split(maxsplit=1)[0].lower()
        return Start() if name == "start" else Command(name)
    return TextEntered(text) if text else None


def _message_created(update: Json, token: str) -> Incoming | None:
    message = update.get("message") or {}
    sender = message.get("sender") or {}
    recipient = message.get("recipient") or {}
    if recipient.get("chat_type") != "dialog" or not sender or sender.get("is_bot"):
        return None
    body = message.get("body") or {}
    user_id = int(sender["user_id"])
    event: Event | None = _contact(body.get("attachments") or [], user_id, token)
    event = event or _text_event(str(body.get("text") or "").strip())
    return Incoming(user_id, _name(sender), event) if event else None


def _callback(update: Json) -> Incoming | None:
    callback = update.get("callback") or {}
    user = callback.get("user") or {}
    payload = callback.get("payload")
    if not user or not isinstance(payload, str):
        return None
    return Incoming(int(user["user_id"]), _name(user), Press(payload), str(callback["callback_id"]))


def parse_update(update: Json, token: str) -> Incoming | None:
    match update.get("update_type"):
        case "bot_started":
            user = update.get("user") or {}
            return Incoming(int(user["user_id"]), _name(user), Start()) if user else None
        case "message_created":
            return _message_created(update, token)
        case "message_callback":
            return _callback(update)
        case _:
            return None
