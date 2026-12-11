"""Russian copy and formatting shared by every messenger."""

from dataclasses import dataclass
from datetime import date, datetime

NBSP = " "
WEEKDAYS = ("пн", "вт", "ср", "чт", "пт", "сб", "вс")
MONTHS = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)  # fmt: skip
MONTHS_SHORT = (
    "янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек",
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class ShopInfo:
    name: str
    address: str
    metro: str
    phone: str
    opens_at: str
    closes_at: str


def price(value: int) -> str:
    return f"{value:,}".replace(",", NBSP) + f"{NBSP}₽"


def price_range(low: int, high: int) -> str:
    if low == high:
        return price(low)
    return f"от {price(low)} до {price(high)}"


def day_long(day: date) -> str:
    return f"{WEEKDAYS[day.weekday()]}, {day.day} {MONTHS[day.month - 1]}"


def day_short(day: date, today: date) -> str:
    offset = (day - today).days
    if offset == 0:
        return "Сегодня"
    if offset == 1:
        return "Завтра"
    return f"{WEEKDAYS[day.weekday()]} {day.day} {MONTHS_SHORT[day.month - 1]}"


def clock(moment: datetime) -> str:
    return moment.strftime("%H:%M")


def when(moment: datetime) -> str:
    return f"{day_long(moment.date())}, {clock(moment)}"


def minutes(value: int) -> str:
    return f"{value}{NBSP}мин"


BACK = "Назад"
HOME = "В начало"
MORE = "Дальше"
EARLIER = "Раньше"
BOOK = "Записаться"
MY = "Мои записи"
CONTACTS = "Контакты"

MENU = "{shop}. Запись к барберу.\nЧто нужно?"
MODE = "Как записаться?"
MODE_BARBER = "К мастеру"
MODE_ANY = "К любому свободному"
MODE_NEAREST = "Ближайшее окно"
BARBER = "Выберите мастера."
SERVICE = "Выберите услугу."
DAY = "Выберите день."
NO_DAYS = "В ближайшие две недели свободного времени нет."
TIME = "{day}. Выберите время."
NO_TIME = "На этот день свободного времени не осталось."
RANGE = "Когда удобно?"
PART = "В какое время?"
NEAREST = "Ближайшие окна. Выберите подходящее."
NO_NEAREST = "В этот промежуток свободных окон нет. Попробуйте другой."
ANY_BARBER = "любой свободный"

CONFIRM = (
    "Проверьте запись.\n\n"
    "Услуга: {service}, {duration}\nМастер: {barber}\nКогда: {when}\nЦена: {price}"
)
CONFIRM_MOVE = (
    "Перенести запись?\n\nУслуга: {service}\nМастер: {barber}\nБыло: {before}\nСтанет: {when}"
)
CONFIRM_BUTTON = "Записаться"
MOVE_BUTTON = "Перенести"

PHONE_WHY_BOOK = "Для записи нужен номер телефона."
PHONE_WHY_LIST = "Записи привязаны к номеру телефона."
PHONE_EXAMPLE = "+7 916 123-45-67"
PHONE_HOW_CONTACT = (
    f"Нажмите кнопку «Поделиться контактом» или введите номер вручную, например {PHONE_EXAMPLE}."
)
PHONE_HOW_TEXT = f"Напишите его, например {PHONE_EXAMPLE}."
CONTACT_BUTTON = "Поделиться контактом"
PHONE_LINK = "Указать телефон"
CONTACT_NOT_OWN = (
    "Нужен ваш собственный номер. Нажмите кнопку «Поделиться контактом» "
    "или введите свой номер вручную."
)
PHONE_INVALID = (
    "Не получилось распознать номер. Нужен российский номер: +7 и 10 цифр, "
    f"например {PHONE_EXAMPLE}."
)
PHONE_INVALID_OR_CONTACT = f"{PHONE_INVALID} Или нажмите кнопку «Поделиться контактом»."

DONE = (
    "Вы записаны.\n\n{service}, {barber}\n{when}\nЦена: {price}\n\n{address}\n\n"
    "Напомним за сутки и за 2 часа."
)
MOVED = "Запись перенесена.\n\n{service}, {barber}\n{when}\n\nНапомним за сутки и за 2 часа."

NOT_LINKED = "Мы пока не знаем ваш номер. Укажите его, и здесь появятся ваши записи."
NO_BOOKINGS = "Предстоящих записей нет."
BOOKINGS = "Ваши записи:\n\n{lines}"
BOOKING = "{service}, {barber}\n{when}\nЦена: {price}"
CHANGE_UNTIL = "Отменить или перенести можно до {deadline}."
CHANGE_CLOSED = "До начала меньше 2 часов: отменить или перенести уже нельзя. Телефон: {phone}"
CANCEL_ASK = "Отменить запись?"
CANCEL_BUTTON = "Отменить"
NOT_ACTIVE = "Запись уже не активна."
CANCEL_YES = "Да, отменить"
CANCEL_NO = "Нет"
CANCELLED = "Запись отменена."
PHONE_SAVED = "Номер сохранён."

CONTACTS_TEXT = "{shop}\n{address}, м. {metro}\nЕжедневно {opens}–{closes}\nТелефон: {phone}"
STALE = "Эти кнопки устарели. Вот актуальный шаг."
USE_BUTTONS = "Выберите вариант кнопкой."
NOT_FOUND = "Запись не найдена."

REMINDER_24H = "Напоминаем: завтра запись в {shop}."
REMINDER_2H = "Через 2 часа запись в {shop}."
REMINDER_ANY = "Напоминаем о записи в {shop}."
REMINDER = "{lead}\n\n{service}, {barber}\n{when}\n{address}"
