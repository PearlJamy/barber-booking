from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from barber.domain.booking import BookingStatus, Channel
from barber.domain.catalog import Barber, BarberLevel, Service
from barber.domain.schedule import ExceptionKind, ScheduleException
from barber.domain.staff import Role, StaffUser
from barber.entrypoints.api.schemas.public import BarberRefOut

SLUG = r"^[a-z0-9-]{2,64}$"
ClockTime = Annotated[
    time, PlainSerializer(lambda t: t.strftime("%H:%M"), return_type=str, when_used="json")
]


class Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class LoginIn(Model):
    login: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)


class StaffUserOut(Model):
    id: int
    login: str
    name: str
    role: Role
    barber_id: int | None

    @classmethod
    def of(cls, user: StaffUser) -> "StaffUserOut":
        return cls(
            id=user.id, login=user.login, name=user.name, role=user.role, barber_id=user.barber_id
        )


class DemoAccountOut(Model):
    login: str
    password: str
    role: Role
    name: str


class IntervalOut(Model):
    start: datetime
    end: datetime


class WorkingOut(Model):
    barber_id: int
    intervals: list[IntervalOut]


class PersonOut(Model):
    id: int
    name: str
    phone: str


class NamedOut(Model):
    id: int
    name: str


class JournalBookingOut(Model):
    id: int
    barber_id: int
    start: datetime
    end: datetime
    status: BookingStatus
    channel: Channel
    client: PersonOut
    service: NamedOut
    price: int
    comment: str


class JournalOut(Model):
    date: date
    barbers: list[BarberRefOut]
    working: list[WorkingOut]
    bookings: list[JournalBookingOut]


class AdminBookingIn(Model):
    service_id: int
    barber_id: int
    start: datetime
    client_name: str = Field(min_length=1, max_length=100)
    client_phone: str = Field(min_length=10, max_length=20)
    comment: str = Field(default="", max_length=500)


class StatusIn(Model):
    status: Literal[BookingStatus.COMPLETED, BookingStatus.NO_SHOW, BookingStatus.CANCELLED]


class AdminBarberOut(Model):
    id: int
    slug: str
    name: str
    level: BarberLevel
    bio: str
    photo_url: str | None
    active: bool

    @classmethod
    def of(cls, b: Barber) -> "AdminBarberOut":
        return cls(
            id=b.id,
            slug=b.slug,
            name=b.name,
            level=b.level,
            bio=b.bio,
            photo_url=b.photo_url,
            active=b.active,
        )


class BarberIn(Model):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(pattern=SLUG)
    level: BarberLevel
    bio: str = Field(default="", max_length=1000)


class BarberPatch(Model):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    level: BarberLevel | None = None
    bio: str | None = Field(default=None, max_length=1000)
    active: bool | None = None


class ShiftIO(Model):
    weekday: int = Field(ge=0, le=6)
    start: ClockTime
    end: ClockTime


class WeeklyIn(Model):
    weekly: list[ShiftIO]


class ExceptionIn(Model):
    kind: ExceptionKind
    date_from: date
    date_to: date
    start_time: ClockTime | None = None
    end_time: ClockTime | None = None
    note: str = Field(default="", max_length=200)


class ExceptionOut(ExceptionIn):
    id: int

    @classmethod
    def of(cls, e: ScheduleException) -> "ExceptionOut":
        return cls(
            id=e.id or 0,
            kind=e.kind,
            date_from=e.date_from,
            date_to=e.date_to,
            start_time=e.start_time,
            end_time=e.end_time,
            note=e.note,
        )


class ScheduleOut(Model):
    weekly: list[ShiftIO]
    exceptions: list[ExceptionOut]


class LevelRateIO(Model):
    level: BarberLevel
    multiplier: float


class MultiplierIn(Model):
    multiplier: float = Field(ge=0.5, le=5)

    @property
    def value(self) -> Decimal:
        return Decimal(str(round(self.multiplier, 2)))


class AdminServiceOut(Model):
    id: int
    slug: str
    name: str
    description: str
    duration_min: int
    base_price: int
    active: bool
    prices: dict[BarberLevel, int]

    @classmethod
    def of(cls, s: Service, prices: dict[BarberLevel, int]) -> "AdminServiceOut":
        return cls(
            id=s.id,
            slug=s.slug,
            name=s.name,
            description=s.description,
            duration_min=s.duration_min,
            base_price=s.base_price,
            active=s.active,
            prices=prices,
        )


class ServiceIn(Model):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(pattern=SLUG)
    description: str = Field(default="", max_length=1000)
    duration_min: int = Field(ge=15, le=480, multiple_of=15)
    base_price: int = Field(gt=0, le=1_000_000)


class ServicePatch(Model):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    duration_min: int | None = Field(default=None, ge=15, le=480, multiple_of=15)
    base_price: int | None = Field(default=None, gt=0, le=1_000_000)
    active: bool | None = None


class OverrideOut(Model):
    barber_id: int
    service_id: int
    price: int


class PricingOut(Model):
    levels: list[LevelRateIO]
    services: list[AdminServiceOut]
    overrides: list[OverrideOut]


class PriceIn(Model):
    price: int | None = Field(default=None, gt=0, le=1_000_000)
