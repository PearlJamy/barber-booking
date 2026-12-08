"""Keeps each chat's dialog state between updates and serialises updates of one chat."""

import asyncio
from collections import Counter
from typing import Any, Protocol

from barber.application.dialog.engine import Dialog
from barber.application.dialog.events import Chat, Event, Start, TextEntered
from barber.application.dialog.screen import Screen
from barber.application.dialog.state import DialogState


class DialogStore(Protocol):
    async def load(self, channel: str, chat_id: str) -> dict[str, Any] | None: ...
    async def save(self, channel: str, chat_id: str, state: dict[str, Any]) -> None: ...


class DialogRunner:
    """Load state, run the engine, save state. Updates of one chat never interleave."""

    def __init__(self, dialog: Dialog, store: DialogStore) -> None:
        self._dialog = dialog
        self._store = store
        self._locks: dict[str, asyncio.Lock] = {}
        self._waiting: Counter[str] = Counter()

    @property
    def channel(self) -> str:
        return self._dialog.profile.channel.value

    async def process(self, chat: Chat, event: Event) -> Screen:
        key = chat.chat_id
        lock = self._locks.setdefault(key, asyncio.Lock())
        self._waiting[key] += 1
        try:
            async with lock:
                raw = await self._store.load(self.channel, key)
                if raw is None and isinstance(event, TextEntered):
                    # A newcomer's first words ("привет") open the menu like the start button.
                    event = Start()
                state, screen = await self._dialog.handle(chat, DialogState.from_dict(raw), event)
                await self._store.save(self.channel, key, state.to_dict())
        finally:
            self._waiting[key] -= 1
            if not self._waiting[key]:
                del self._waiting[key], self._locks[key]
        return screen
