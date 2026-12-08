from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from barber.application.availability import NearestSlot, Slot
from barber.application.catalog import BarberCard, PricedService
from barber.domain.booking import Booking, BookingStatus, Channel
from barber.domain.catalog import Barber, BarberLevel, Service
from barber.domain.clients import Client


class Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class ShopOut(Model):
    name: str
    address: str
    metro: str
    phone: str
    timezone: str
    opens_at: str
    closes_at: str
    cancel_cutoff_hours: int
    booking_horizon_days: int


class BarberRefOut(Model):
    id: int
    name: str
    level: BarberLevel

    @classmethod
    def of(cls, barber: Barber) -> "BarberRefOut":
        return cls(id=barber.id, name=barber.name, level=barber.level)


class BarberOut(Model):
    id: int
    slug: str
    name: str
    level: BarberLevel
    bio: str
    photo_url: str | None
    next_free_at: datetime | None

    @classmethod
    def of(cls, card: BarberCard) -> "BarberOut":
        b = card.barber
        return cls(
            id=b.id,
            slug=b.slug,
            name=b.name,
            level=b.level,
            bio=b.bio,
            photo_url=b.photo_url,
            next_free_at=card.next_free_at,
        )


class ServiceOut(Model):
    id: int
    slug: str
    name: str
    description: str
    duration_min: int
    price_from: int
    price_to: int
    price: int | None

    @classmethod
    def of(cls, item: PricedService) -> "ServiceOut":
        s = item.service
        return cls(
            id=s.id,
            slug=s.slug,
            name=s.name,
            description=s.description,
            duration_min=s.duration_min,
            price_from=item.price_from,
            price_to=item.price_to,
            price=item.price,
        )


class DayOut(Model):
    date: date
    has_slots: bool


class SlotOut(Model):
    start: datetime
    end: datetime
    barber_ids: list[int]

    @classmethod
    def of(cls, slot: Slot) -> "SlotOut":
        return cls(start=slot.period.start, end=slot.period.end, barber_ids=list(slot.barber_ids))


class NearestSlotOut(Model):
    start: datetime
    end: datetime
    barber: BarberRefOut
    price: int

    @classmethod
    def of(cls, slot: NearestSlot) -> "NearestSlotOut":
        return cls(
            start=slot.period.start,
            end=slot.period.end,
            barber=BarberRefOut.of(slot.barber),
            price=slot.price,
        )


class PhoneIn(Model):
    phone: str = Field(min_length=10, max_length=20)


class ChallengeOut(Model):
    request_id: str
    expires_at: datetime
    demo_code: str | None


class ConfirmIn(Model):
    request_id: str = Field(max_length=32)
    code: str = Field(min_length=4, max_length=8)
    name: str = Field(min_length=1, max_length=100)


class ClientOut(Model):
    id: int
    name: str
    phone: str

    @classmethod
    def of(cls, client: Client) -> "ClientOut":
        return cls(id=client.id, name=client.name, phone=client.phone)


class BookingIn(Model):
    service_id: int
    barber_id: int | None = None
    start: datetime
    comment: str = Field(default="", max_length=500)


class RescheduleIn(Model):
    start: datetime
    barber_id: int | None = None


class ServiceRefOut(Model):
    id: int
    name: str
    duration_min: int


class BookingOut(Model):
    id: int
    start: datetime
    end: datetime
    status: BookingStatus
    channel: Channel
    barber: BarberRefOut
    service: ServiceRefOut
    price: int
    comment: str
    changeable_until: datetime

    @classmethod
    def of(
        cls, booking: Booking, barber: Barber, service: Service, changeable_until: datetime
    ) -> "BookingOut":
        return cls(
            id=booking.id or 0,
            start=booking.period.start,
            end=booking.period.end,
            status=booking.status,
            channel=booking.channel,
            barber=BarberRefOut.of(barber),
            service=ServiceRefOut(
                id=service.id, name=service.name, duration_min=service.duration_min
            ),
            price=booking.price,
            comment=booking.comment,
            changeable_until=changeable_until,
        )
