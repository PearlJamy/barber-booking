import logging
from collections.abc import Mapping
from datetime import timedelta

from barber.application.context import ShopContext
from barber.application.ports import (
    Notifier,
    OutboxMessage,
    Reminder,
    UnitOfWork,
    UnitOfWorkFactory,
)
from barber.domain.booking import BookingStatus, Channel

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 5
MESSENGERS = (Channel.TELEGRAM, Channel.VK, Channel.MAX)


class ReminderDispatcher:
    """Delivers due outbox messages to the client's channel, with retries and backoff."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        ctx: ShopContext,
        notifiers: Mapping[Channel, Notifier],
        fallback: Notifier,
    ) -> None:
        self._uow_factory = uow_factory
        self._ctx = ctx
        self._notifiers = notifiers
        self._fallback = fallback

    async def run_once(self, limit: int = 50) -> int:
        async with self._uow_factory() as uow:
            now = self._ctx.now()
            messages = await uow.outbox.claim_due(now, limit)
            for message in messages:
                try:
                    await self._deliver(uow, message)
                except Exception as exc:  # noqa: BLE001 - one bad message must not stop the batch
                    logger.warning("reminder %s failed: %s", message.id, exc)
                    retry = message.attempts + 1 < MAX_ATTEMPTS
                    delay = timedelta(minutes=2**message.attempts)
                    await uow.outbox.mark_failed(
                        message.id or 0, str(exc)[:500], now + delay if retry else None
                    )
                else:
                    await uow.outbox.mark_sent(message.id or 0, now)
            await uow.commit()
            return len(messages)

    async def _deliver(self, uow: UnitOfWork, message: OutboxMessage) -> None:
        booking = await uow.bookings.get(message.booking_id or 0)
        client = await uow.clients.get(message.client_id)
        if booking is None or client is None or booking.status != BookingStatus.CONFIRMED:
            return
        barber = await uow.catalog.barber(booking.barber_id)
        service = await uow.catalog.service(booking.service_id)
        if barber is None or service is None:
            return
        reminder = Reminder(client, booking, barber, service, message.kind)
        accounts = await uow.clients.accounts(client.id)
        preferred = [message.channel, *MESSENGERS]
        for channel in preferred:
            notifier = self._notifiers.get(channel)
            if channel in accounts and notifier is not None:
                await notifier.notify(accounts[channel], reminder)
                return
        await self._fallback.notify(client.phone, reminder)
