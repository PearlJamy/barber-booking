"""Serialisable dialog state: where the chat is and what has been chosen so far."""

from dataclasses import asdict, dataclass, field, fields, replace
from datetime import date, datetime
from enum import StrEnum
from typing import Any, Self, TypedDict, Unpack

STATE_VERSION = 1
NONCE_MODULO = 1000


class Step(StrEnum):
    MENU = "menu"
    CONTACTS = "contacts"
    MODE = "mode"
    BARBER = "barber"
    SERVICE = "service"
    DAY = "day"
    TIME = "time"
    RANGE = "range"
    PART = "part"
    NEAREST = "nearest"
    CONFIRM = "confirm"
    PHONE = "phone"
    DONE = "done"
    MY = "my"
    BOOKING = "booking"
    CANCEL = "cancel"


class Mode(StrEnum):
    BARBER = "barber"
    ANY = "any"
    NEAREST = "nearest"


@dataclass(frozen=True, slots=True)
class Draft:
    """Choices of the booking (or reschedule) being assembled."""

    mode: Mode | None = None
    barber_id: int | None = None
    service_id: int | None = None
    day: date | None = None
    start: datetime | None = None
    days: str | None = None
    part: str | None = None
    reschedule_id: int | None = None

    def to_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        for key in ("day", "start"):
            value = raw[key]
            raw[key] = value.isoformat() if value is not None else None
        return raw

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Self:
        known = {f.name for f in fields(cls)}
        data = {k: v for k, v in raw.items() if k in known}
        mode = data.get("mode")
        day = data.get("day")
        start = data.get("start")
        data["mode"] = Mode(mode) if mode else None
        data["day"] = date.fromisoformat(day) if day else None
        data["start"] = datetime.fromisoformat(start) if start else None
        return cls(**data)


class DraftChanges(TypedDict, total=False):
    barber_id: int | None
    service_id: int
    day: date
    start: datetime | None
    days: str
    part: str


class StateChanges(TypedDict, total=False):
    draft: Draft
    page: int
    booking_id: int | None


@dataclass(frozen=True, slots=True)
class DialogState:
    step: Step = Step.MENU
    draft: Draft = field(default_factory=Draft)
    page: int = 0
    booking_id: int | None = None
    nonce: int = 0

    def go(self, step: Step, **changes: Unpack[StateChanges]) -> Self:
        """Move to a step; the page always resets unless given explicitly."""
        changes.setdefault("page", 0)
        return replace(self, step=step, **changes)

    def with_draft(self, **changes: Unpack[DraftChanges]) -> Self:
        return replace(self, draft=replace(self.draft, **changes))

    def next_nonce(self) -> Self:
        return replace(self, nonce=(self.nonce + 1) % NONCE_MODULO)

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": STATE_VERSION,
            "step": self.step.value,
            "draft": self.draft.to_dict(),
            "page": self.page,
            "booking_id": self.booking_id,
            "nonce": self.nonce,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> Self:
        """Unknown or broken payloads (older schema, manual edits) start a fresh dialog."""
        if not raw or raw.get("v") != STATE_VERSION:
            return cls()
        try:
            return cls(
                step=Step(raw["step"]),
                draft=Draft.from_dict(raw.get("draft") or {}),
                page=int(raw.get("page", 0)),
                booking_id=raw.get("booking_id"),
                nonce=int(raw.get("nonce", 0)),
            )
        except (KeyError, TypeError, ValueError):
            return cls()
