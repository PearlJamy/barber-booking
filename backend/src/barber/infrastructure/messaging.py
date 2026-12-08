import logging

from barber.application.ports import Reminder

logger = logging.getLogger(__name__)


class DemoCodeSender:
    """Sends nothing: the demo shows the code on screen instead of an SMS."""

    async def send(self, phone: str, code: str) -> bool:  # noqa: ARG002 - SMS gateway seam
        logger.info("verification code issued for %s***", phone[:5])
        return False


class LogNotifier:
    """Fallback channel for clients without a messenger: an SMS gateway would go here."""

    async def notify(self, external_id: str, reminder: Reminder) -> None:
        logger.info(
            "reminder %s for booking %s to %s***",
            reminder.kind,
            reminder.booking.id,
            external_id[:5],
        )
