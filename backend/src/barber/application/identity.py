import hmac
import secrets
from dataclasses import replace
from datetime import timedelta
from hashlib import sha256

from barber.application.context import ShopContext
from barber.application.ports import CodeSender, PhoneChallenge, UnitOfWork
from barber.domain.booking import Channel
from barber.domain.clients import Client, normalize_phone
from barber.domain.errors import CodeExpiredError, TooManyRequestsError, WrongCodeError

CODE_TTL = timedelta(minutes=5)
MAX_ATTEMPTS = 5
MAX_REQUESTS = 3
REQUEST_WINDOW = timedelta(minutes=10)


def _hash(challenge_id: str, code: str) -> str:
    return sha256(f"{challenge_id}:{code}".encode()).hexdigest()


class Identity:
    """One client across channels, recognised by a verified phone number."""

    def __init__(self, uow: UnitOfWork, ctx: ShopContext, sender: CodeSender) -> None:
        self._uow = uow
        self._ctx = ctx
        self._sender = sender

    async def request_code(self, raw_phone: str) -> tuple[PhoneChallenge, str | None]:
        phone = normalize_phone(raw_phone)
        now = self._ctx.now()
        if await self._uow.challenges.count_since(phone, now - REQUEST_WINDOW) >= MAX_REQUESTS:
            raise TooManyRequestsError
        challenge_id = secrets.token_urlsafe(16)
        code = f"{secrets.randbelow(10_000):04d}"
        challenge = PhoneChallenge(
            challenge_id, phone, _hash(challenge_id, code), now, now + CODE_TTL
        )
        await self._uow.challenges.add(challenge)
        delivered = await self._sender.send(phone, code)
        return challenge, None if delivered else code

    async def confirm_code(self, challenge_id: str, code: str, name: str) -> Client:
        challenge = await self._uow.challenges.get(challenge_id)
        if challenge is None or challenge.consumed or challenge.expires_at < self._ctx.now():
            raise CodeExpiredError
        if challenge.attempts >= MAX_ATTEMPTS:
            raise TooManyRequestsError
        if not hmac.compare_digest(challenge.code_hash, _hash(challenge_id, code.strip())):
            await self._uow.challenges.save(replace(challenge, attempts=challenge.attempts + 1))
            raise WrongCodeError
        await self._uow.challenges.save(replace(challenge, consumed=True))
        return await self.client_for_phone(challenge.phone, name)

    async def client_for_phone(self, raw_phone: str, name: str) -> Client:
        phone = normalize_phone(raw_phone)
        name = name.strip() or "Гость"
        client = await self._uow.clients.by_phone(phone)
        if client is None:
            return await self._uow.clients.add(name, phone)
        if name != client.name:
            await self._uow.clients.rename(client.id, name)
            client = replace(client, name=name)
        return client

    async def link_messenger(
        self, channel: Channel, external_id: str, raw_phone: str, name: str
    ) -> Client:
        """A messenger shared a phone (e.g. Telegram contact): bind the chat to that client."""
        client = await self.client_for_phone(raw_phone, name)
        await self._uow.clients.link_account(client.id, channel, external_id)
        return client

    async def by_messenger(self, channel: Channel, external_id: str) -> Client | None:
        return await self._uow.clients.by_account(channel, external_id)
