"""Platform-neutral view model of one bot message and the compact button payloads."""

from dataclasses import dataclass, field, replace
from typing import Self

MAX_PAYLOAD_BYTES = 64  # Telegram callback_data limit, the tightest of the three platforms


@dataclass(frozen=True, slots=True)
class Action:
    """What a button asks for. Scoped actions carry the nonce of the screen they belong to."""

    name: str
    arg: str = ""
    nonce: int | None = None

    def encode(self) -> str:
        text = f"{self.name}:{self.arg}" if self.arg else self.name
        if self.nonce is not None:
            text = f"{text}@{self.nonce}"
        if len(text.encode()) > MAX_PAYLOAD_BYTES:
            msg = f"payload too long: {text}"
            raise ValueError(msg)
        return text

    @classmethod
    def decode(cls, payload: str) -> Self | None:
        body, at, nonce = payload.partition("@")
        name, _, arg = body.partition(":")
        if not name or (at and not nonce.isdigit()):
            return None
        return cls(name, arg, int(nonce) if at else None)


@dataclass(frozen=True, slots=True)
class Button:
    label: str
    payload: str
    primary: bool = False


@dataclass(frozen=True, slots=True)
class Screen:
    text: str
    rows: tuple[tuple[Button, ...], ...] = ()
    request_contact: bool = False
    remove_keyboard: bool = False
    toast: str | None = None

    @property
    def buttons(self) -> list[Button]:
        return [b for row in self.rows for b in row]

    def with_keyboard_removed(self) -> Self:
        return replace(self, remove_keyboard=True)

    def with_notice(self, notice: str | None) -> Self:
        if not notice:
            return self
        if not notice.endswith((".", "!", "?")):
            notice += "."
        return replace(self, text=f"{notice}\n\n{self.text}", toast=self.toast or notice)


@dataclass
class Keyboard:
    """Collects button rows for a screen; scoped buttons get the current nonce."""

    nonce: int
    rows: list[tuple[Button, ...]] = field(default_factory=list)

    def scoped(self, label: str, name: str, arg: str = "", *, primary: bool = False) -> Button:
        return Button(label, Action(name, arg, self.nonce).encode(), primary)

    @staticmethod
    def global_(label: str, name: str) -> Button:
        return Button(label, Action(name).encode())

    def row(self, *buttons: Button) -> Self:
        if buttons:
            self.rows.append(buttons)
        return self

    def grid(self, buttons: list[Button], width: int) -> Self:
        for i in range(0, len(buttons), width):
            self.row(*buttons[i : i + width])
        return self

    def build(self) -> tuple[tuple[Button, ...], ...]:
        return tuple(self.rows)
