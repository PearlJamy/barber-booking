# 0006. Schedules, prices and staff roles

Status: accepted, 2026-12-08

## Schedules

A barber has a weekly template (several shifts per weekday, a gap between them is a break) and
dated exceptions: `day_off`, `vacation` (whole days or a time window), `break` (cut a window) and
`extra_hours` (add a window, even on a day off). Working time for a day is computed in the
domain (`working_intervals`); nothing is materialised per day, so editing the template changes
the future immediately.

## Prices

`price = round(base_price × level multiplier, 50 ₽)`, levels `junior / middle / top`
(1.0 / 1.3 / 1.6 by default, editable). A per-barber override replaces the computed price for one
service. The price is fixed on the booking at creation and on reschedule.

## Roles

| Role | Can |
|------|-----|
| owner | everything |
| admin | journal of all barbers, front-desk bookings, schedules, pricing (read), stats |
| barber | own journal column, mark own visits |

Permissions are an enum mapped to roles in the domain; use cases call `staff.require(...)` and
`require_barber_scope(...)`, so API, bots and future clients share one rule set.

## Statistics

Revenue (completed visits, with the previous period of the same length), barber utilisation
(booked minutes / working minutes from the schedule), no-show rate, bookings by channel, top
services and new vs returning clients are computed from one query over the period.
