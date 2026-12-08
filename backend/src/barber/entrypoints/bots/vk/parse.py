"""VK Bots Long Poll updates -> dialog events."""

import json
from dataclasses import dataclass
from typing import Any

from barber.application.dialog import Chat, Command, Event, Press, Start, TextEntered

START_WORDS = {"начать", "start", "/start"}


@dataclass(frozen=True, slots=True)
class ButtonEvent:
    """A pressed callback button: must be acknowledged, and its message is the one to edit."""

    event_id: str
    message_id: int


@dataclass(frozen=True, slots=True)
class Incoming:
    peer_id: int
    user_id: int
    event: Event
    button: ButtonEvent | None = None

    def chat(self, name: str = "") -> Chat:
        return Chat(str(self.peer_id), str(self.user_id), name)


def _payload(raw: object) -> dict[str, Any]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return {}
    return raw if isinstance(raw, dict) else {}


def _text_event(text: str, payload: dict[str, Any]) -> Event | None:
    if payload.get("command") == "start" or text.lower() in START_WORDS:
        return Start()
    if isinstance(payload.get("p"), str):
        return Press(payload["p"])
    if text.startswith("/") and len(text) > 1:
        return Command(text[1:].split(maxsplit=1)[0].lower())
    return TextEntered(text) if text else None


def _message_new(obj: dict[str, Any]) -> Incoming | None:
    message = obj.get("message") or {}
    peer_id, user_id = int(message.get("peer_id", 0)), int(message.get("from_id", 0))
    # A private dialog has peer_id == from_id; in a group conversation they differ.
    # User ids are not bounded by 2e9 any more (new accounts get 12-digit ids).
    if peer_id != user_id or peer_id <= 0:
        return None
    text = str(message.get("text") or "").strip()
    event = _text_event(text, _payload(message.get("payload")))
    return Incoming(peer_id, user_id, event) if event else None


def _message_event(obj: dict[str, Any]) -> Incoming | None:
    peer_id, user_id = int(obj.get("peer_id", 0)), int(obj.get("user_id", 0))
    payload = _payload(obj.get("payload")).get("p")
    if peer_id != user_id or not isinstance(payload, str):
        return None
    button = ButtonEvent(str(obj["event_id"]), int(obj.get("conversation_message_id", 0)))
    return Incoming(peer_id, user_id, Press(payload), button)


def parse_update(update: dict[str, Any]) -> Incoming | None:
    obj = update.get("object") or {}
    match update.get("type"):
        case "message_new":
            return _message_new(obj)
        case "message_event":
            return _message_event(obj)
        case _:
            return None
