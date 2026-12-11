"""Wiring shared by the three bot processes."""

import asyncio
import logging
import signal
from collections.abc import Awaitable, Callable, Coroutine
from typing import Any

from pydantic import SecretStr

from barber.application.dialog import ChannelProfile, Dialog, DialogRunner, ShopInfo
from barber.infrastructure.container import Container
from barber.infrastructure.db.engine import make_session_factory
from barber.infrastructure.db.repositories.dialogs import SqlDialogStore
from barber.infrastructure.settings import Settings, get_settings

logger = logging.getLogger("barber.bots")
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)
Serve = Callable[[Settings, str], Coroutine[Any, Any, None]]


class Background:
    """Handles updates as background tasks (one chat stays ordered by the dialog runner)."""

    def __init__(self, handle: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
        self._handle = handle
        self._tasks: set[asyncio.Task[None]] = set()

    def dispatch(self, update: dict[str, Any]) -> None:
        task = asyncio.create_task(self._guarded(update))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _guarded(self, update: dict[str, Any]) -> None:
        try:
            await self._handle(update)
        except Exception:
            logger.exception("update failed")

    async def drain(self) -> None:
        await asyncio.gather(*self._tasks, return_exceptions=True)


def shop_info(settings: Settings) -> ShopInfo:
    return ShopInfo(
        name=settings.shop_name,
        address=settings.shop_address,
        metro=settings.shop_metro,
        phone=settings.shop_phone,
        opens_at=settings.opens_at,
        closes_at=settings.closes_at,
    )


def build_runner(container: Container, profile: ChannelProfile) -> DialogRunner:
    shop = shop_info(container.settings)
    dialog = Dialog(container.uow, container.ctx, container.picker, shop, profile)
    return DialogRunner(dialog, SqlDialogStore(make_session_factory(container.engine)))


async def until_stopped(work: Coroutine[Any, Any, None]) -> None:
    """Run the bot loop until SIGINT or SIGTERM, then let it clean up."""
    task = asyncio.create_task(work)
    loop = asyncio.get_running_loop()
    for sig in STOP_SIGNALS:
        loop.add_signal_handler(sig, task.cancel)
    try:
        await task
    except asyncio.CancelledError:
        logger.info("stopped")
    finally:
        for sig in STOP_SIGNALS:
            loop.remove_signal_handler(sig)


def run_bot(name: str, token_of: Callable[[Settings], SecretStr | None], serve: Serve) -> None:
    """Entry point of a bot process. Without a token the bot is off and idles until stopped."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    token = token_of(settings)
    if token is None or not token.get_secret_value():
        logger.info("%s bot is off: its token is not configured", name)
        asyncio.run(until_stopped(park()))
        return
    asyncio.run(until_stopped(serve(settings, token.get_secret_value())))


async def park() -> None:
    """Idle forever: a bot that is off keeps running, so `restart: unless-stopped` holds."""
    await asyncio.Event().wait()
