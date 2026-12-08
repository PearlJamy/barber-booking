# 0007. Payments, reviews and a waitlist are ports, not features

Status: accepted, 2026-12-08

The demo does not take prepayments, collect reviews or keep a waitlist. Each has a seam in
`application/extensions.py`:

- `PaymentGateway.create_payment(booking, amount)` — call after `Bookings.create` and keep the
  booking unconfirmed until a webhook arrives;
- `ReviewRequests.request_review(booking)` — enqueue through the outbox after `completed`;
- `Waitlist.on_slot_released(booking)` — already called on every cancellation (`NoWaitlist` by
  default).

Adding one means an adapter in `infrastructure` and a line in the container; no use case changes.
