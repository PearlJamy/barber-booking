from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from barber.domain.errors import ChangeWindowClosedError, InvalidTransitionError, TooLateError
from barber.domain.slots import BookingPolicy
from barber.domain.time_range import TimeRange


class Channel(StrEnum):
    WEB = "web"
    TELEGRAM = "telegram"
    VK = "vk"
    MAX = "max"
    ADMIN = "admin"


class BookingStatus(StrEnum):
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


TRANSITIONS: dict[BookingStatus, frozenset[BookingStatus]] = {
    BookingStatus.CONFIRMED: frozenset(
        {BookingStatus.COMPLETED, BookingStatus.CANCELLED, BookingStatus.NO_SHOW}
    ),
    BookingStatus.COMPLETED: frozenset({BookingStatus.NO_SHOW}),
    BookingStatus.NO_SHOW: frozenset({BookingStatus.COMPLETED}),
    BookingStatus.CANCELLED: frozenset(),
}
OUTCOMES = frozenset({BookingStatus.COMPLETED, BookingStatus.NO_SHOW})


@dataclass(frozen=True, slots=True)
class Booking:
    id: int | None
    barber_id: int
    service_id: int
    client_id: int
    period: TimeRange
    price: int
    channel: Channel
    status: BookingStatus = BookingStatus.CONFIRMED
    comment: str = ""
    created_at: datetime | None = None

    @property
    def active(self) -> bool:
        return self.status != BookingStatus.CANCELLED

    def changeable_until(self, policy: BookingPolicy) -> datetime:
        return self.period.start - policy.change_cutoff

    def ensure_changeable(self, now: datetime, policy: BookingPolicy) -> None:
        if self.status != BookingStatus.CONFIRMED:
            raise InvalidTransitionError
        if now > self.changeable_until(policy):
            raise ChangeWindowClosedError

    def with_status(self, status: BookingStatus, now: datetime) -> "Booking":
        if status not in TRANSITIONS[self.status]:
            raise InvalidTransitionError
        if status in OUTCOMES and now < self.period.start:
            raise InvalidTransitionError("Отметить визит можно после начала записи")
        return replace(self, status=status)

    def moved_to(self, barber_id: int, period: TimeRange, price: int) -> "Booking":
        return replace(self, barber_id=barber_id, period=period, price=price)


def ensure_bookable(start: datetime, now: datetime, policy: BookingPolicy) -> None:
    if start < now + policy.min_notice:
        raise TooLateError
    horizon = now.date().toordinal() + policy.horizon_days
    if start.date().toordinal() > horizon:
        raise TooLateError("Запись открыта только на ближайшие две недели")
