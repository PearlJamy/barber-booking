"""A recording aiogram session: Telegram methods are answered locally, nothing leaves the test."""

import json
from collections.abc import AsyncGenerator
from typing import Any

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import TelegramMethod
from aiogram.methods.base import TelegramType

USER = {"id": 7, "is_bot": False, "first_name": "Иван", "last_name": "Петров"}
BOT_USER = {"id": 1, "is_bot": True, "first_name": "БарберПлюс", "username": "barber_book_app"}


class RecordingSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[TelegramMethod[Any]] = []
        self.errors: dict[str, str] = {}
        self._next_id = 100

    def of(self, name: str) -> list[TelegramMethod[Any]]:
        return [c for c in self.calls if type(c).__name__ == name]

    def _result(self, method: TelegramMethod[Any]) -> object:
        name = type(method).__name__
        if name == "GetMe":
            return BOT_USER
        if name in {"SendMessage", "EditMessageText"}:
            self._next_id += 1
            chat_id = getattr(method, "chat_id", 7)
            chat = {"id": chat_id, "type": "private"}
            return {"message_id": self._next_id, "date": 1, "chat": chat, "text": "ok"}
        return True

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,  # noqa: ASYNC109 - signature fixed by aiogram
    ) -> TelegramType:
        del timeout
        self.calls.append(method)
        error = self.errors.get(type(method).__name__)
        if error:
            content = json.dumps({"ok": False, "error_code": 400, "description": error})
            self.check_response(bot, method, 400, content)  # raises the matching error
        content = json.dumps({"ok": True, "result": self._result(method)})
        result = self.check_response(bot, method, 200, content).result
        assert result is not None
        return result

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,  # noqa: ASYNC109 - signature fixed by aiogram
        chunk_size: int = 65536,
        raise_for_status: bool = True,  # noqa: FBT001, FBT002 - signature fixed by aiogram
    ) -> AsyncGenerator[bytes]:
        del url, headers, timeout, chunk_size, raise_for_status
        yield b""

    async def close(self) -> None:
        return None
