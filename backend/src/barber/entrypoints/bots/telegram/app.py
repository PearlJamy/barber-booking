"""Telegram bot: long polling with aiogram, one router that feeds the shared dialog."""

import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import BotCommand, CallbackQuery, Message

from barber.application.dialog import DialogRunner
from barber.application.dialog.profile import TELEGRAM
from barber.entrypoints.bots.telegram.parse import (
    callback_chat,
    callback_event,
    chat_of,
    message_event,
)
from barber.infrastructure.bots import build_runner
from barber.infrastructure.container import build_container
from barber.infrastructure.messengers.telegram import TelegramScreens
from barber.infrastructure.settings import Settings

logger = logging.getLogger("barber.bots.telegram")
COMMANDS = [
    BotCommand(command="start", description="Главное меню"),
    BotCommand(command="my", description="Мои записи"),
    BotCommand(command="contacts", description="Адрес и телефон"),
]


def build_router(runner: DialogRunner, screens: TelegramScreens) -> Router:
    router = Router(name="booking")

    @router.message(F.chat.type == "private")
    async def on_message(message: Message) -> None:
        chat, event = chat_of(message), message_event(message)
        if chat is None or event is None:
            return
        screen = await runner.process(chat, event)
        await screens.send(message.chat.id, screen)

    @router.callback_query()
    async def on_button(query: CallbackQuery) -> None:
        chat, event = callback_chat(query), callback_event(query)
        if chat is None or event is None or query.message is None:
            await query.answer()
            return
        screen = await runner.process(chat, event)
        await query.answer(screen.toast)
        await screens.edit(query.message.chat.id, query.message.message_id, screen)

    return router


async def serve(settings: Settings, token: str) -> None:
    container = build_container(settings)
    bot = Bot(token)
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(build_runner(container, TELEGRAM), TelegramScreens(bot)))
    try:
        me = await bot.get_me()
        await bot.set_my_commands(COMMANDS)
        logger.info("polling as @%s", me.username)
        await dispatcher.start_polling(bot, allowed_updates=["message", "callback_query"])
    finally:
        await container.close()
