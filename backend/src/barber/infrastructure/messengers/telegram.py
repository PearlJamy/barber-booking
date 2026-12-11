"""Telegram rendering of dialog screens (inline keyboards, contact request) and reminders."""

import logging
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from barber.application.dialog import Screen, ShopInfo
from barber.application.dialog.reminder import reminder_screen
from barber.application.dialog.texts import CONTACT_BUTTON, PHONE_EXAMPLE
from barber.application.ports import Reminder

logger = logging.getLogger(__name__)
CONTACT_HINT = "Кнопка «Поделиться контактом» под полем ввода. Или напишите номер сообщением."
KEYBOARD_GONE = "Клавиатура скрыта."
NOT_MODIFIED = "message is not modified"


def inline_markup(screen: Screen) -> InlineKeyboardMarkup | None:
    if not screen.rows:
        return None
    rows = [
        [InlineKeyboardButton(text=b.label, callback_data=b.payload) for b in row]
        for row in screen.rows
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contact_markup() -> ReplyKeyboardMarkup:
    button = KeyboardButton(text=CONTACT_BUTTON, request_contact=True)
    return ReplyKeyboardMarkup(
        keyboard=[[button]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder=PHONE_EXAMPLE,
    )


class TelegramScreens:
    """Shows dialog screens in a chat: edits the message a button was on, or sends a new one."""

    def __init__(self, bot: Bot) -> None:
        self._bot = bot

    async def send(self, chat_id: int, screen: Screen) -> None:
        await self._before(chat_id, screen)
        await self._bot.send_message(chat_id, screen.text, reply_markup=inline_markup(screen))
        await self._after(chat_id, screen)

    async def edit(self, chat_id: int, message_id: int, screen: Screen) -> None:
        await self._before(chat_id, screen)
        try:
            await self._bot.edit_message_text(
                screen.text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=inline_markup(screen),
            )
        except TelegramBadRequest as error:
            if NOT_MODIFIED not in str(error):
                logger.info("cannot edit message %s, sending a new one: %s", message_id, error)
                await self._bot.send_message(
                    chat_id, screen.text, reply_markup=inline_markup(screen)
                )
        await self._after(chat_id, screen)

    async def _before(self, chat_id: int, screen: Screen) -> None:
        # A reply keyboard only goes away with a message; this one is deleted right after.
        if screen.remove_keyboard:
            note = await self._bot.send_message(
                chat_id, KEYBOARD_GONE, reply_markup=ReplyKeyboardRemove()
            )
            await self._bot.delete_message(chat_id, note.message_id)

    async def _after(self, chat_id: int, screen: Screen) -> None:
        if screen.request_contact:
            await self._bot.send_message(chat_id, CONTACT_HINT, reply_markup=contact_markup())


class TelegramNotifier:
    """Reminders are rare, so each one opens and closes its own HTTP session."""

    def __init__(
        self, token: str, tz: ZoneInfo, shop: ShopInfo, session: BaseSession | None = None
    ) -> None:
        self._token = token
        self._tz = tz
        self._shop = shop
        self._session = session

    async def notify(self, external_id: str, reminder: Reminder) -> None:
        screen = reminder_screen(reminder, self._tz, self._shop)
        async with Bot(self._token, session=self._session) as bot:
            await TelegramScreens(bot).send(int(external_id), screen)
