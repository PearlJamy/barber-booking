from datetime import datetime, timedelta

from barber.application.dialog import Command
from barber.application.dialog.state import Step
from barber.domain.booking import Channel
from tests.fakes import TZ, Store
from tests.unit.dialog.conftest import PHONE, Bot

TOMORROW_NOON = datetime(2026, 12, 8, 12, 0, tzinfo=TZ)


def _only_booking(store: Store) -> tuple[int, datetime, int, Channel]:
    (booking,) = store.bookings.values()
    return booking.barber_id, booking.period.start, booking.price, booking.channel


async def test_menu_offers_three_entries(tg: Bot) -> None:
    screen = await tg.start()
    assert screen.text.startswith("БарберПлюс")
    assert tg.labels() == ["Записаться", "Мои записи", "Контакты"]


async def test_specific_barber_flow_asks_for_contact_then_books(tg: Bot, store: Store) -> None:
    await tg.start()
    await tg.press("Записаться", "К мастеру")
    assert "Артём, топ-барбер" in tg.text
    await tg.press("Артём")
    assert "Стрижка, 60 мин: 2 900 ₽" in tg.text
    await tg.press("Стрижка", "Завтра")
    assert tg.text.endswith("вт, 8 декабря. Выберите время.")
    await tg.press("12:00")
    assert "Мастер: Артём\nКогда: вт, 8 декабря, 12:00\nЦена: 2 900 ₽" in tg.text
    phone = await tg.press("Записаться")
    assert phone.request_contact
    assert "Поделиться контактом" in phone.text
    done = await tg.contact()
    assert done.text.startswith("Вы записаны.")
    assert done.remove_keyboard
    artem = next(b.id for b in store.barbers.values() if b.name == "Артём")
    assert _only_booking(store) == (artem, TOMORROW_NOON, 2900, Channel.TELEGRAM)
    assert store.accounts == {(Channel.TELEGRAM, "100"): next(iter(store.clients))}
    assert store.clients[next(iter(store.clients))].phone == PHONE


async def test_any_barber_flow_skips_barber_choice_and_assigns_one(tg: Bot, store: Store) -> None:
    await tg.start()
    await tg.press("Мои записи", "Указать телефон")
    await tg.contact()
    await tg.press("Записаться", "К любому свободному")
    assert "Стрижка, 60 мин: от 1 800 ₽ до 2 900 ₽" in tg.text
    await tg.press("Стрижка", "Завтра", "12:00")
    assert "Мастер: любой свободный" in tg.text
    done = await tg.press("Записаться")
    assert done.text.startswith("Вы записаны.")
    assert not done.remove_keyboard
    barber_id, start, _, _ = _only_booking(store)
    assert start == TOMORROW_NOON
    assert barber_id in store.barbers


async def test_nearest_window_flow(tg: Bot, store: Store) -> None:
    await tg.start()
    await tg.press("Записаться", "Ближайшее окно", "Борода")
    assert tg.text.endswith("Когда удобно?")
    await tg.press("Завтра", "Вечер")
    first = tg.screen.buttons[0]
    assert first.label.startswith("Завтра 17:00, ")
    await tg.press(first.label, "Записаться")
    await tg.contact()
    _, start, price, _ = _only_booking(store)
    assert start == datetime(2026, 12, 8, 17, 0, tzinfo=TZ)
    assert price in {1000, 1600}


async def test_nearest_window_reports_empty_range(tg: Bot, store: Store) -> None:
    for barber in store.barbers.values():
        store.weekly[barber.id] = []
    await tg.start()
    await tg.press("Записаться", "Ближайшее окно", "Борода", "Сегодня", "Любое время")
    assert "свободных окон нет" in tg.text


async def test_vk_takes_typed_phone_and_rejects_bad_one(vk: Bot, store: Store) -> None:
    await vk.start()
    await vk.press("Записаться", "К мастеру", "Егор", "Борода", "Завтра", "10:00", "Записаться")
    assert not vk.screen.request_contact
    assert "Напишите его" in vk.screen.text
    await vk.type("12345")
    assert vk.screen.text.startswith("Нужен российский номер")
    assert vk.state().step == Step.PHONE
    done = await vk.type("8 (916) 123-45-67")
    assert done.text.startswith("Вы записаны.")
    assert not done.remove_keyboard
    assert next(iter(store.clients.values())).phone == PHONE
    assert _only_booking(store)[3] == Channel.VK


async def test_known_phone_keeps_existing_client_name(vk: Bot, store: Store) -> None:
    store.add_client("Пётр", PHONE)
    await vk.start()
    await vk.press("Мои записи", "Указать телефон")
    await vk.type(PHONE)
    assert vk.state().step == Step.MY
    assert [c.name for c in store.clients.values()] == ["Пётр"]


async def test_telegram_requires_own_contact(tg: Bot) -> None:
    await tg.start()
    await tg.press("Мои записи", "Указать телефон")
    await tg.type(PHONE)
    assert tg.screen.text.startswith("Нажмите кнопку «Поделиться контактом»")
    await tg.contact(own=False)
    assert tg.screen.text.startswith("Нужен ваш собственный номер")
    assert tg.state().step == Step.PHONE
    await tg.contact()
    assert tg.state().step == Step.MY
    assert tg.screen.remove_keyboard


async def test_contact_outside_phone_step_is_saved(tg: Bot, store: Store) -> None:
    await tg.start()
    screen = await tg.contact()
    assert screen.text.startswith("Номер сохранён.")
    assert tg.state().step == Step.MENU
    assert store.accounts


async def test_days_cover_only_free_days_and_page_on_vk(vk: Bot, store: Store) -> None:
    egor = next(b.id for b in store.barbers.values() if b.name == "Егор")
    store.weekly[egor] = [w for w in store.weekly[egor] if w.weekday != 2]
    await vk.start()
    await vk.press("Записаться", "К мастеру", "Егор", "Стрижка")
    assert "ср 9 дек" not in vk.labels()
    assert vk.labels()[:2] == ["Сегодня", "Завтра"]
    assert "Дальше" in vk.labels()
    await vk.press("Дальше")
    assert "Раньше" in vk.labels()
    assert vk.state().page == 1


async def test_time_pages_on_vk(vk: Bot) -> None:
    await vk.start()
    await vk.press("Записаться", "К мастеру", "Егор", "Борода", "Завтра")
    assert vk.labels()[:6] == ["10:00", "10:15", "10:30", "10:45", "11:00", "11:15"]
    await vk.press("Дальше")
    assert vk.labels()[0] == "11:30"


async def test_commands(tg: Bot) -> None:
    await tg.send(Command("my"))
    assert tg.state().step == Step.MY
    await tg.send(Command("contacts"))
    assert "Покровка, 17, м. Чистые пруды" in tg.text
    assert "Ежедневно 10:00–22:00" in tg.text
    await tg.send(Command("help"))
    assert tg.state().step == Step.MENU


async def test_free_text_outside_phone_points_to_buttons(tg: Bot) -> None:
    await tg.start()
    screen = await tg.type("привет")
    assert screen.text.startswith("Выберите вариант кнопкой.")
    assert tg.state().step == Step.MENU


async def test_today_slots_respect_minimum_notice(tg: Bot) -> None:
    tg.clock.current += timedelta(hours=3)  # 12:00
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Борода", "Сегодня")
    assert tg.labels()[0] == "12:30"
