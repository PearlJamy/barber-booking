"""VK community bot API over httpx: Bots Long Poll, messages with inline callback keyboards."""

import json
import secrets
from dataclasses import dataclass, replace
from typing import Any
from zoneinfo import ZoneInfo

import httpx2 as httpx

from barber.application.dialog import Screen, ShopInfo
from barber.application.dialog.reminder import reminder_screen
from barber.application.ports import Reminder

API_URL = "https://api.vk.com/method/"
API_VERSION = "5.199"
POLL_WAIT = 25
POLL_TIMEOUT = POLL_WAIT + 10
OUTDATED_TS = 1


class VkError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(f"VK API error {code}: {message}")
        self.code = code


class LongPollExpiredError(Exception):
    """The long poll key is no longer valid: ask for a new server."""


@dataclass(frozen=True, slots=True)
class LongPoll:
    server: str
    key: str
    ts: str


def keyboard(screen: Screen) -> str:
    """Inline keyboard JSON with callback buttons; the dialog payload travels as {"p": ...}."""
    rows = [
        [
            {
                "action": {
                    "type": "callback",
                    "label": b.label,
                    "payload": json.dumps({"p": b.payload}, separators=(",", ":")),
                },
                "color": "primary" if b.primary else "secondary",
            }
            for b in row
        ]
        for row in screen.rows
    ]
    return json.dumps({"inline": True, "buttons": rows}, ensure_ascii=False)


class VkApi:
    def __init__(self, token: str, http: httpx.AsyncClient) -> None:
        self._token = token
        self._http = http

    async def call(self, method: str, **params: str | int) -> Any:  # noqa: ANN401 - JSON
        data = {**params, "access_token": self._token, "v": API_VERSION}
        response = await self._http.post(API_URL + method, data=data)
        response.raise_for_status()
        body = response.json()
        if "error" in body:
            error = body["error"]
            raise VkError(int(error.get("error_code", 0)), str(error.get("error_msg", "")))
        return body["response"]

    async def long_poll(self, group_id: int) -> LongPoll:
        found = await self.call("groups.getLongPollServer", group_id=group_id)
        return LongPoll(found["server"], found["key"], str(found["ts"]))

    async def poll(self, lp: LongPoll) -> tuple[list[dict[str, Any]], LongPoll]:
        params: dict[str, str | int] = {
            "act": "a_check",
            "key": lp.key,
            "ts": lp.ts,
            "wait": POLL_WAIT,
        }
        response = await self._http.get(lp.server, params=params, timeout=POLL_TIMEOUT)
        response.raise_for_status()
        body = response.json()
        failed = body.get("failed")
        if failed == OUTDATED_TS:
            return [], replace(lp, ts=str(body["ts"]))
        if failed:
            raise LongPollExpiredError
        return body.get("updates", []), replace(lp, ts=str(body["ts"]))

    async def send(self, peer_id: int, screen: Screen) -> None:
        params: dict[str, str | int] = {
            "peer_id": peer_id,
            "random_id": secrets.randbelow(2**31),
            "message": screen.text,
        }
        if screen.rows:
            params["keyboard"] = keyboard(screen)
        await self.call("messages.send", **params)

    async def edit(self, peer_id: int, message_id: int, screen: Screen) -> None:
        await self.call(
            "messages.edit",
            peer_id=peer_id,
            conversation_message_id=message_id,
            message=screen.text,
            keyboard=keyboard(screen),
        )

    async def answer_event(
        self, event_id: str, user_id: int, peer_id: int, toast: str | None
    ) -> None:
        params: dict[str, str | int] = {
            "event_id": event_id,
            "user_id": user_id,
            "peer_id": peer_id,
        }
        if toast:
            params["event_data"] = json.dumps({"type": "show_snackbar", "text": toast[:90]})
        await self.call("messages.sendMessageEventAnswer", **params)

    async def user_name(self, user_id: int) -> str:
        users = await self.call("users.get", user_ids=user_id)
        if not users:
            return ""
        return f"{users[0].get('first_name', '')} {users[0].get('last_name', '')}".strip()


class VkNotifier:
    """Reminders are rare, so each one opens and closes its own HTTP client."""

    def __init__(
        self,
        token: str,
        tz: ZoneInfo,
        shop: ShopInfo,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._token = token
        self._tz = tz
        self._shop = shop
        self._transport = transport

    async def notify(self, external_id: str, reminder: Reminder) -> None:
        async with httpx.AsyncClient(timeout=10, transport=self._transport) as http:
            screen = reminder_screen(reminder, self._tz, self._shop)
            await VkApi(self._token, http).send(int(external_id), screen)
