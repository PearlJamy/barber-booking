from datetime import UTC, datetime

from barber.domain.assignment import Candidate, FairRotation, LeastLoaded

EARLY = datetime(2026, 12, 1, tzinfo=UTC)
LATE = datetime(2026, 12, 5, tzinfo=UTC)


def test_least_loaded_goes_first() -> None:
    candidates = [Candidate(1, 120, None), Candidate(2, 30, LATE), Candidate(3, 60, None)]
    assert LeastLoaded().order(candidates) == [2, 3, 1]


def test_ties_rotate_fairly() -> None:
    candidates = [Candidate(1, 60, LATE), Candidate(2, 60, EARLY), Candidate(3, 60, None)]
    assert LeastLoaded().order(candidates) == [3, 2, 1]


def test_rotation_is_stable_by_id() -> None:
    candidates = [Candidate(5, 0, None), Candidate(4, 0, None)]
    assert FairRotation().order(candidates) == [4, 5]


def test_strategy_is_pluggable() -> None:
    class Reverse:
        def order(self, candidates: object) -> list[int]:  # noqa: ARG002 - fixed order
            return [5, 4]

    assert LeastLoaded(tie_breaker=Reverse()).order(
        [Candidate(4, 0, None), Candidate(5, 0, None)]
    ) == [5, 4]
