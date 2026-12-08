"""Background worker: delivers due reminders from the outbox."""

import asyncio
import logging
import signal
from typing import Protocol

from barber.application.reminders import ReminderDispatcher
from barber.infrastructure.container import build_container
from barber.infrastructure.messaging import LogNotifier
from barber.infrastructure.notifiers import build_notifiers
from barber.infrastructure.settings import get_settings

logger = logging.getLogger("barber.worker")
POLL_SECONDS = 30.0


class Batch(Protocol):
    async def run_once(self, limit: int = 50) -> int: ...


async def serve(dispatcher: Batch, stop: asyncio.Event, poll_seconds: float = POLL_SECONDS) -> None:
    """Runs batches until `stop` is set; a failed batch is logged and retried next round."""
    while not stop.is_set():
        try:
            processed = await dispatcher.run_once()
        except Exception:
            logger.exception("reminder batch failed")
            processed = 0
        if processed:
            logger.info("processed %d reminders", processed)
        try:
            await asyncio.wait_for(stop.wait(), timeout=poll_seconds)
        except TimeoutError:
            continue


async def run() -> None:
    container = build_container(get_settings())
    notifiers = build_notifiers(container.settings)
    dispatcher = ReminderDispatcher(container.uow, container.ctx, notifiers, LogNotifier())
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    logger.info("worker started, channels: %s", ", ".join(notifiers) or "none")
    try:
        await serve(dispatcher, stop)
    finally:
        await container.close()


def main() -> None:  # pragma: no cover - process entry point
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(run())


if __name__ == "__main__":  # pragma: no cover
    main()
