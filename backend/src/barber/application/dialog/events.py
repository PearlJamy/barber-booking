"""What a messenger adapter can tell the dialog about one incoming update."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Chat:
    """A private chat with one person. `user_id` is the messenger account bound to a client."""

    chat_id: str
    user_id: str
    name: str = ""


@dataclass(frozen=True, slots=True)
class Start:
    """/start, the messenger's own start button or a first message."""


@dataclass(frozen=True, slots=True)
class Command:
    name: str


@dataclass(frozen=True, slots=True)
class Press:
    payload: str


@dataclass(frozen=True, slots=True)
class TextEntered:
    text: str


@dataclass(frozen=True, slots=True)
class ContactShared:
    """A phone from the messenger's contact button.

    `own` is True only when the adapter has proved the contact belongs to the sender.
    """

    phone: str
    own: bool
    name: str = ""


Event = Start | Command | Press | TextEntered | ContactShared
