"""Max bot: long polling of the Max Bot API feeding the shared dialog."""

import asyncio
import logging

import httpx2 as httpx

from barber.application.dialog import DialogRunner
from barber.application.dialog.profile import MAX
from barber.entrypoints.bots.max.parse import Json, parse_update
from barber.infrastructure.bots import Background, build_runner
from barber.infrastructure.container import build_container
from barber.infrastructure.messengers.max import MaxApi, MaxError
from barber.infrastructure.settings import Settings

logger = logging.getLogger("barber.bots.max")
RETRY_SECONDS = 3.0
COMMANDS = [("start", "Главное меню"), ("my", "Мои записи"), ("contacts", "Адрес и телефон")]


class MaxBot:
    def __init__(self, api: MaxApi, runner: DialogRunner) -> None:
        self._api = api
        self._runner = runner
        self.background = Background(self.handle)

    async def handle(self, update: Json) -> None:
        incoming = parse_update(update, self._api.token)
        if incoming is None:
            return
        screen = await self._runner.process(incoming.chat, incoming.event)
        if incoming.callback_id is None:
            await self._api.send(incoming.user_id, screen)
        else:
            await self._api.answer(incoming.callback_id, screen)

    async def poll_once(self, marker: int | None) -> int | None:
        """One long poll request; its updates are handled in the background."""
        try:
            updates, marker = await self._api.updates(marker)
        except (httpx.HTTPError, MaxError) as error:
            logger.warning("long poll failed: %s", error)
            await asyncio.sleep(RETRY_SECONDS)
            return marker
        for update in updates:
            self.background.dispatch(update)
        return marker

    async def poll_forever(self) -> None:
        marker: int | None = None
        while True:
            marker = await self.poll_once(marker)


async def serve(settings: Settings, token: str) -> None:
    container = build_container(settings)
    try:
        async with httpx.AsyncClient() as http:
            api = MaxApi(token, http)
            me = await api.me()
            await api.set_commands(COMMANDS)
            logger.info("polling as %s", me.get("username") or me.get("user_id"))
            await MaxBot(api, build_runner(container, MAX)).poll_forever()
    finally:
        await container.close()
