import asyncio

import pytest

from barber.entrypoints.worker import serve


class Batches:
    def __init__(self, stop: asyncio.Event, results: list[int | Exception]) -> None:
        self.stop = stop
        self.results = results
        self.calls = 0

    async def run_once(self, limit: int = 50) -> int:
        assert limit == 50
        self.calls += 1
        result = self.results.pop(0)
        if not self.results:
            self.stop.set()
        if isinstance(result, Exception):
            raise result
        return result


async def test_worker_survives_a_failed_batch(caplog: pytest.LogCaptureFixture) -> None:
    stop = asyncio.Event()
    batches = Batches(stop, [RuntimeError("db down"), 3, 0])
    with caplog.at_level("INFO"):
        await serve(batches, stop, poll_seconds=0.01)
    assert batches.calls == 3
    assert "reminder batch failed" in caplog.text
    assert "processed 3 reminders" in caplog.text
