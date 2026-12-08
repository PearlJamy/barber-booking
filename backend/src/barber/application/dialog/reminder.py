from zoneinfo import ZoneInfo

from barber.application.dialog import texts
from barber.application.dialog.screen import Button, Screen
from barber.application.dialog.texts import ShopInfo
from barber.application.ports import Reminder

LEADS = {"reminder_24h": texts.REMINDER_24H, "reminder_2h": texts.REMINDER_2H}


def reminder_screen(reminder: Reminder, tz: ZoneInfo, shop: ShopInfo) -> Screen:
    """The reminder message; its button opens «Мои записи» in the same bot."""
    lead = LEADS.get(reminder.kind, texts.REMINDER_ANY).format(shop=shop.name)
    text = texts.REMINDER.format(
        lead=lead,
        service=reminder.service.name,
        barber=reminder.barber.name,
        when=texts.when(reminder.booking.period.start.astimezone(tz)),
        address=f"{shop.address}, м. {shop.metro}",
    )
    return Screen(text, ((Button(texts.MY, "my"),),))
