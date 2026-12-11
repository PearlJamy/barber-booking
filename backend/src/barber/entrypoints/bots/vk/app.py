"""VK community bot: Bots Long Poll loop feeding the shared dialog."""

import asyncio
import logging
from typing import Any

import httpx2 as httpx

from barber.application.dialog import DialogRunner
from barber.application.dialog.profile import VK
from barber.entrypoints.bots.vk.parse import parse_update
from barber.infrastructure.bots import Background, build_runner, park
from barber.infrastructure.container import build_container
from barber.infrastructure.messengers.vk import LongPoll, LongPollExpiredError, VkApi, VkError
from barber.infrastructure.settings import Settings

logger = logging.getLogger("barber.bots.vk")
RETRY_SECONDS = 3.0


class VkBot:
    def __init__(self, api: VkApi, runner: DialogRunner) -> None:
        self._api = api
        self._runner = runner
        self._names: dict[int, str] = {}
        self.background = Background(self.handle)

    async def handle(self, update: dict[str, Any]) -> None:
        incoming = parse_update(update)
        if incoming is None:
            return
        name = "" if incoming.button else await self._name(incoming.user_id)
        screen = await self._runner.process(incoming.chat(name), incoming.event)
        button = incoming.button
        if button is None:
            await self._api.send(incoming.peer_id, screen)
            return
        await self._api.answer_event(
            button.event_id, incoming.user_id, incoming.peer_id, screen.toast
        )
        try:
            await self._api.edit(incoming.peer_id, button.message_id, screen)
        except VkError as error:
            logger.info("cannot edit message, sending a new one: %s", error)
            await self._api.send(incoming.peer_id, screen)

    async def _name(self, user_id: int) -> str:
        if user_id not in self._names:
            try:
                self._names[user_id] = await self._api.user_name(user_id)
            except (VkError, httpx.HTTPError):
                return ""
        return self._names[user_id]

    async def poll_once(self, group_id: int, lp: LongPoll | None) -> LongPoll | None:
        """One long poll request; its updates are handled in the background."""
        try:
            lp = lp or await self._api.long_poll(group_id)
            updates, lp = await self._api.poll(lp)
        except LongPollExpiredError:
            return None
        except (httpx.HTTPError, VkError) as error:
            logger.warning("long poll failed: %s", error)
            await asyncio.sleep(RETRY_SECONDS)
            return None
        for update in updates:
            self.background.dispatch(update)
        return lp

    async def poll_forever(self, group_id: int) -> None:
        lp: LongPoll | None = None
        while True:
            lp = await self.poll_once(group_id, lp)


async def serve(settings: Settings, token: str) -> None:
    if settings.vk_group_id is None:
        logger.info("VK bot is off: BARBER_VK_GROUP_ID is not configured")
        await park()
        return
    container = build_container(settings)
    try:
        async with httpx.AsyncClient(timeout=15) as http:
            bot = VkBot(VkApi(token, http), build_runner(container, VK))
            logger.info("polling community %s", settings.vk_group_id)
            await bot.poll_forever(settings.vk_group_id)
    finally:
        await container.close()
