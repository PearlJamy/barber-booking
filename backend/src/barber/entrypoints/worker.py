"""Background worker: delivers due reminders from the outbox."""

import asyncio
import logging
import signal

from barber.application.reminders import ReminderDispatcher
from barber.infrastructure.container import build_container
from barber.infrastructure.messaging import LogNotifier
from barber.infrastructure.notifiers import build_notifiers
from barber.infrastructure.settings import get_settings

logger = logging.getLogger("barber.worker")
POLL_SECONDS = 30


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
        while not stop.is_set():
            try:
                sent = await dispatcher.run_once()
            except Exception:
                logger.exception("reminder batch failed")
                sent = 0
            if sent:
                logger.info("processed %d reminders", sent)
            await asyncio.wait([asyncio.create_task(stop.wait())], timeout=POLL_SECONDS)
    finally:
        await container.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(run())


if __name__ == "__main__":
    main()
