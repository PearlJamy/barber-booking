# 0003. Three booking modes and a pluggable "any barber" strategy

Status: accepted, 2026-12-08

## Context

Clients come with different intentions: "my barber", "this time, anyone", "as soon as possible
this week, in the evening". Booking widgets that support only one entry point push the other two
groups to call the shop.

## Decision

The same availability service answers all three questions:

| Mode | API | Result |
|------|-----|--------|
| Specific barber at a time | `GET /availability/slots?barber_id=` | free starts of that barber |
| Any barber at a time | `GET /availability/slots` | union of starts with the list of free barbers |
| Nearest slot in a range | `GET /availability/nearest` | chronological list, one barber per start |

Slots are derived on the fly from working intervals minus active bookings, aligned to a
15-minute grid, with a 30-minute minimum notice and a 14-day horizon (`BookingPolicy`).

When the client leaves the barber open, the server picks one through `BarberPicker`
(`domain/assignment.py`). The default `LeastLoaded` orders candidates by booked minutes that day;
ties go to `FairRotation`, which prefers whoever got an automatic booking longest ago
(`barbers.last_auto_assigned_at`). The strategy is injected through the container, so a shop can
switch to "cheapest first" or "senior first" without touching use cases.

## Consequences

- The picker returns an order, not one barber: if the first insert loses a race (ADR 0004), the
  next candidate is tried inside the same request.
- "Nearest" uses the same picker to show who would serve each start, so the list and the final
  booking agree.
