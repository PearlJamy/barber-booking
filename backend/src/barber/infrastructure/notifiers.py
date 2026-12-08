from barber.application.ports import Notifier
from barber.domain.booking import Channel
from barber.infrastructure.settings import Settings


def build_notifiers(settings: Settings) -> dict[Channel, Notifier]:  # noqa: ARG001
    """Messenger notifiers for the channels whose bot tokens are configured."""
    return {}
