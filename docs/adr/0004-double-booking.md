# 0004. Double booking is impossible at the database level

Status: accepted, 2026-12-08

## Decision

`bookings` carries an exclusion constraint:

```sql
EXCLUDE USING gist (barber_id WITH =, tstzrange(starts_at, ends_at) WITH &&)
WHERE (status <> 'cancelled')
```

The application still checks the schedule and busy time first, but only to produce friendly
errors (`outside_schedule`, `slot_taken`). Correctness comes from the constraint: two transactions
that pass the check at the same moment cannot both commit.

The repository inserts inside a savepoint and maps SQLSTATE `23P01` to `SlotTakenError`. The
transaction stays usable, so "any barber" bookings fall through to the next candidate, and a
reschedule that loses the race leaves the original booking intact.

## Verification

`tests/integration/test_double_booking.py` fires ten parallel HTTP requests for one slot
(exactly one `201`, nine `409 slot_taken`), parallel "any barber" requests (each barber is
booked once), and parallel raw inserts that bypass the application entirely.
