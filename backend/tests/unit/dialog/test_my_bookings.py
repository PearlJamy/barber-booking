from dataclasses import replace
from datetime import datetime, timedelta

from barber.application.dialog import Press
from barber.application.dialog.state import Step
from barber.domain.booking import BookingStatus
from tests.fakes import NOW, TZ, Store
from tests.unit.dialog.conftest import Bot, add_booking, link

TOMORROW_NOON = datetime(2026, 12, 8, 12, 0, tzinfo=TZ)


async def test_unknown_chat_is_asked_for_phone(tg: Bot) -> None:
    await tg.start()
    screen = await tg.press("Мои записи")
    assert screen.text.startswith("Мы пока не знаем ваш номер.")
    phone = await tg.press("Указать телефон")
    assert phone.text.startswith("Записи привязаны к номеру телефона.")
    assert phone.request_contact
    await tg.press("Назад")
    assert tg.state().step == Step.MY


async def test_list_shows_only_upcoming_confirmed(tg: Bot, store: Store) -> None:
    client = link(store, tg)
    add_booking(store, client, TOMORROW_NOON)
    add_booking(store, client, NOW - timedelta(days=1))
    cancelled = add_booking(store, client, TOMORROW_NOON + timedelta(hours=3))
    store.bookings[cancelled.id or 0] = replace(cancelled, status=BookingStatus.CANCELLED)
    await tg.start()
    await tg.press("Мои записи")
    assert tg.labels() == ["Завтра 12:00, Стрижка", "Записаться", "В начало"]
    assert tg.text == "Ваши записи:\n\nСтрижка, Артём\nвт, 8 декабря, 12:00\nЦена: 2 900 ₽"


async def test_empty_list(tg: Bot, store: Store) -> None:
    link(store, tg)
    await tg.start()
    screen = await tg.press("Мои записи")
    assert screen.text == "Предстоящих записей нет."


async def test_cancel_with_confirmation(tg: Bot, store: Store) -> None:
    booking = add_booking(store, link(store, tg), TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи", "Завтра 12:00")
    assert "Отменить или перенести можно до вт, 8 декабря, 10:00." in tg.text
    await tg.press("Отменить", "Нет")
    assert tg.state().step == Step.BOOKING
    await tg.press("Отменить")
    assert tg.text.startswith("Отменить запись?")
    screen = await tg.press("Да, отменить")
    assert screen.text.startswith("Запись отменена.")
    assert screen.toast == "Запись отменена."
    assert tg.state().step == Step.MY
    assert store.bookings[booking.id or 0].status == BookingStatus.CANCELLED


async def test_reschedule_keeps_barber_and_service(tg: Bot, store: Store) -> None:
    booking = add_booking(store, link(store, tg), TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи", "Завтра 12:00", "Перенести")
    assert tg.state().step == Step.DAY
    await tg.press("Назад")
    assert tg.state().step == Step.BOOKING
    await tg.press("Перенести", "Завтра", "15:00")
    assert "Было: вт, 8 декабря, 12:00\nСтанет: вт, 8 декабря, 15:00" in tg.text
    done = await tg.press("Перенести")
    assert done.text.startswith("Запись перенесена.")
    moved = store.bookings[booking.id or 0]
    assert moved.period.start == TOMORROW_NOON + timedelta(hours=3)
    assert moved.barber_id == booking.barber_id


async def test_change_window_closed_hides_actions(tg: Bot, store: Store) -> None:
    add_booking(store, link(store, tg), NOW + timedelta(hours=1, minutes=30))
    await tg.start()
    await tg.press("Мои записи", "Сегодня 10:30")
    assert "отменить или перенести уже нельзя. Телефон: +7 495 123-45-67" in tg.text
    assert tg.labels() == ["Назад", "В начало"]


async def test_window_closing_between_screens_is_explained(tg: Bot, store: Store) -> None:
    add_booking(store, link(store, tg), TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи", "Завтра 12:00")
    tg.clock.current = TOMORROW_NOON - timedelta(hours=1)
    screen = await tg.press("Отменить")
    assert screen.text.startswith("Отменить или перенести запись можно не позже чем за 2 часа")
    assert tg.state().step == Step.BOOKING
    assert "Отменить" not in tg.labels()


async def test_reschedule_after_window_closed(tg: Bot, store: Store) -> None:
    add_booking(store, link(store, tg), TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи", "Завтра 12:00", "Перенести", "Завтра", "15:00")
    tg.clock.current = TOMORROW_NOON - timedelta(hours=1)
    await tg.press("Перенести")
    assert tg.state().step == Step.BOOKING
    assert tg.text.startswith("Отменить или перенести запись можно не позже чем за 2 часа")


async def test_inactive_booking_is_marked(tg: Bot, store: Store) -> None:
    booking = add_booking(store, link(store, tg), TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи", "Завтра 12:00")
    store.bookings[booking.id or 0] = replace(booking, status=BookingStatus.CANCELLED)
    await tg.type("?")
    assert tg.text.endswith("Запись уже не активна.")


async def test_vanished_booking_falls_back_to_menu(tg: Bot, store: Store) -> None:
    booking = add_booking(store, link(store, tg), TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи", "Завтра 12:00")
    del store.bookings[booking.id or 0]
    screen = await tg.type("?")
    assert tg.state().step == Step.MENU
    assert screen.text.startswith("Выберите вариант кнопкой.\n\nЗапись не найдена.")


async def test_foreign_booking_is_not_opened(tg: Bot, store: Store) -> None:
    link(store, tg)
    stranger = store.add_client("Чужой", "+79990000000")
    foreign = add_booking(store, stranger.id, TOMORROW_NOON)
    await tg.start()
    await tg.press("Мои записи")
    payload = f"bk:{foreign.id}@{tg.state().nonce}"
    screen = await tg.send(Press(payload))
    assert screen.text.startswith("Запись не найдена.")
    assert tg.state().step == Step.MENU
