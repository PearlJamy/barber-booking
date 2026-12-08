"""Extension points that are deliberately not implemented in the demo (see ADR 0004)."""

from typing import Protocol

from barber.domain.booking import Booking


class PaymentGateway(Protocol):
    async def create_payment(self, booking: Booking, amount: int) -> str:
        """Returns a payment URL for prepayment."""
        ...


class ReviewRequests(Protocol):
    async def request_review(self, booking: Booking) -> None: ...


class Waitlist(Protocol):
    async def on_slot_released(self, booking: Booking) -> None:
        """Called after a cancellation so a waiting client can take the slot."""
        ...


class NoWaitlist:
    async def on_slot_released(self, booking: Booking) -> None:
        del booking
