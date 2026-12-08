"""Max Bot API (dev.max.ru/docs-api) over httpx: long polling, inline keyboards, contacts."""

import hashlib
import hmac
from typing import Any
from zoneinfo import ZoneInfo

import httpx2 as httpx

from barber.application.dialog import Screen, ShopInfo
from barber.application.dialog.reminder import reminder_screen
from barber.application.dialog.texts import CONTACT_BUTTON
from barber.application.ports import Reminder

API_URL = "https://platform-api2.max.ru"
POLL_TIMEOUT = 30
UPDATE_TYPES = ("bot_started", "message_created", "message_callback")
Json = dict[str, Any]


class MaxError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(f"Max API error {status} {code}: {message}")
        self.status = status
        self.code = code


def keyboard(screen: Screen) -> list[Json]:
    """Attachments for a message: one inline keyboard, the contact request on top."""
    rows: list[list[Json]] = [
        [
            {
                "type": "callback",
                "text": b.label,
                "payload": b.payload,
                "intent": "positive" if b.primary else "default",
            }
            for b in row
        ]
        for row in screen.rows
    ]
    if screen.request_contact:
        rows.insert(0, [{"type": "request_contact", "text": CONTACT_BUTTON}])
    if not rows:
        return []
    return [{"type": "inline_keyboard", "payload": {"buttons": rows}}]


def message_body(screen: Screen) -> Json:
    return {"text": screen.text, "attachments": keyboard(screen)}


def vcf_phone(vcf: str) -> str | None:
    """The phone from a vCard, e.g. `TEL;TYPE=cell:79990000000`."""
    for line in vcf.replace("\\r\\n", "\n").replace("\r\n", "\n").split("\n"):
        name, _, value = line.partition(":")
        if name.split(";", 1)[0].upper() == "TEL" and value.strip():
            return value.strip()
    return None


def contact_is_genuine(token: str, vcf: str, digest: str) -> bool:
    """Max signs contacts from its own button: hash = HMAC-SHA256(bot token, vcf_info)."""
    if not digest:
        return False
    variants = {vcf, vcf.replace("\\r\\n", "\r\n")}
    return any(
        hmac.compare_digest(
            hmac.new(token.encode(), v.encode(), hashlib.sha256).hexdigest(), digest.lower()
        )
        for v in variants
    )


class MaxApi:
    def __init__(self, token: str, http: httpx.AsyncClient, base_url: str = API_URL) -> None:
        self.token = token
        self._http = http
        self._base = base_url.rstrip("/")

    async def _call(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        body: Json | None = None,
    ) -> Json:
        response = await self._http.request(
            method,
            self._base + path,
            params=params,
            json=body,
            headers={"Authorization": self.token},
            timeout=POLL_TIMEOUT + 10,
        )
        data: Json = response.json() if response.content else {}
        if response.is_error or data.get("success") is False:
            raise MaxError(
                response.status_code, str(data.get("code", "")), str(data.get("message", ""))
            )
        return data

    async def me(self) -> Json:
        return await self._call("GET", "/me")

    async def set_commands(self, commands: list[tuple[str, str]]) -> None:
        listed = [{"name": name, "description": about} for name, about in commands]
        await self._call("PATCH", "/me/commands", body={"commands": listed})

    async def updates(self, marker: int | None) -> tuple[list[Json], int | None]:
        params: dict[str, str | int] = {"timeout": POLL_TIMEOUT, "types": ",".join(UPDATE_TYPES)}
        if marker is not None:
            params["marker"] = marker
        data = await self._call("GET", "/updates", params=params)
        return list(data.get("updates", [])), data.get("marker", marker)

    async def send(self, user_id: int, screen: Screen) -> None:
        await self._call(
            "POST", "/messages", params={"user_id": user_id}, body=message_body(screen)
        )

    async def answer(self, callback_id: str, screen: Screen) -> None:
        """Acknowledge a button and replace the message it was on with the new screen."""
        body: Json = {"message": message_body(screen)}
        if screen.toast:
            body["notification"] = screen.toast
        await self._call("POST", "/answers", params={"callback_id": callback_id}, body=body)


class MaxNotifier:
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
        async with httpx.AsyncClient(transport=self._transport) as http:
            screen = reminder_screen(reminder, self._tz, self._shop)
            await MaxApi(self._token, http).send(int(external_id), screen)
