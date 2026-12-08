from zoneinfo import ZoneInfo

from barber.application.ports import Notifier
from barber.domain.booking import Channel
from barber.infrastructure.bots import shop_info
from barber.infrastructure.messengers.max import MaxNotifier
from barber.infrastructure.messengers.telegram import TelegramNotifier
from barber.infrastructure.messengers.vk import VkNotifier
from barber.infrastructure.settings import Settings


def build_notifiers(settings: Settings) -> dict[Channel, Notifier]:
    """Messenger notifiers for the channels whose bot tokens are configured."""
    tz, shop = ZoneInfo(settings.timezone), shop_info(settings)
    notifiers: dict[Channel, Notifier] = {}
    if settings.telegram_bot_token:
        token = settings.telegram_bot_token.get_secret_value()
        notifiers[Channel.TELEGRAM] = TelegramNotifier(token, tz, shop)
    if settings.vk_bot_token:
        notifiers[Channel.VK] = VkNotifier(settings.vk_bot_token.get_secret_value(), tz, shop)
    if settings.max_bot_token:
        notifiers[Channel.MAX] = MaxNotifier(settings.max_bot_token.get_secret_value(), tz, shop)
    return notifiers
