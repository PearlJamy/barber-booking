from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Candidate:
    barber_id: int
    booked_minutes: int
    last_assigned_at: datetime | None


class BarberPicker(Protocol):
    """Chooses who serves an "any barber" booking. Candidates are all free at the slot."""

    def order(self, candidates: Sequence[Candidate]) -> list[int]: ...


class FairRotation:
    """Whoever got an automatic booking longest ago (or never) goes first."""

    def order(self, candidates: Sequence[Candidate]) -> list[int]:
        return [c.barber_id for c in sorted(candidates, key=self._key)]

    @staticmethod
    def _key(c: Candidate) -> tuple[bool, datetime | int, int]:
        if c.last_assigned_at is None:
            return (False, 0, c.barber_id)
        return (True, c.last_assigned_at, c.barber_id)


class LeastLoaded:
    """Least booked minutes that day first; ties go to the tie breaker."""

    def __init__(self, tie_breaker: BarberPicker | None = None) -> None:
        self._tie_breaker = tie_breaker or FairRotation()

    def order(self, candidates: Sequence[Candidate]) -> list[int]:
        rotation = {b: i for i, b in enumerate(self._tie_breaker.order(candidates))}
        ranked = sorted(candidates, key=lambda c: (c.booked_minutes, rotation[c.barber_id]))
        return [c.barber_id for c in ranked]
