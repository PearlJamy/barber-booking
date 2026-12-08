from datetime import datetime

import pytest

from barber.application.dialog import Press
from barber.application.dialog.state import Step
from tests.fakes import TZ, Store
from tests.unit.dialog.conftest import Bot, add_booking, link

TOMORROW_NOON = datetime(2026, 12, 8, 12, 0, tzinfo=TZ)


async def test_slot_taken_at_confirm_returns_to_time(tg: Bot, store: Store) -> None:
    link(store, tg)
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Стрижка", "Завтра", "12:00")
    rival = store.add_client("Соперник", "+79990000001")
    add_booking(store, rival.id, TOMORROW_NOON)
    screen = await tg.press("Записаться")
    assert screen.text.startswith("Это время уже заняли. Выберите другое.")
    assert screen.toast == "Это время уже заняли. Выберите другое."
    assert tg.state().step == Step.TIME
    assert tg.state().draft.start is None
    assert "12:00" not in tg.labels()
    assert "13:00" in tg.labels()


async def test_no_free_barber_in_any_mode(tg: Bot, store: Store) -> None:
    link(store, tg)
    await tg.start()
    await tg.press("Записаться", "К любому свободному", "Стрижка", "Завтра", "12:00")
    rival = store.add_client("Соперник", "+79990000001")
    add_booking(store, rival.id, TOMORROW_NOON, "Артём")
    add_booking(store, rival.id, TOMORROW_NOON, "Егор")
    screen = await tg.press("Записаться")
    assert screen.text.startswith("На это время все мастера заняты.")
    assert tg.state().step == Step.TIME


async def test_taken_nearest_slot_returns_to_list(tg: Bot, store: Store) -> None:
    await tg.start()
    await tg.press("Записаться", "Ближайшее окно", "Стрижка", "Завтра", "День")
    label = tg.labels()[0]
    barber = label.split(", ")[1]
    await tg.press(label, "Записаться")
    rival = store.add_client("Соперник", "+79990000001")
    add_booking(store, rival.id, datetime(2026, 12, 8, 13, 0, tzinfo=TZ), barber)
    screen = await tg.contact()
    assert screen.text.startswith("Это время уже заняли.")
    assert tg.state().step == Step.NEAREST
    assert store.accounts


async def test_outdated_button_reshows_current_step(tg: Bot) -> None:
    await tg.start()
    await tg.press("Записаться")
    old = tg.button("К мастеру")
    await tg.press("К любому свободному")
    screen = await tg.send(Press(old))
    assert screen.text.startswith("Эти кнопки устарели. Вот актуальный шаг.")
    assert tg.state().step == Step.SERVICE
    assert "Стрижка" in tg.labels()


async def test_double_tap_does_not_book_twice(tg: Bot, store: Store) -> None:
    link(store, tg)
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Стрижка", "Завтра", "12:00")
    confirm = tg.button("Записаться")
    await tg.send(Press(confirm))
    await tg.send(Press(confirm))
    assert len(store.bookings) == 1
    assert tg.state().step == Step.DONE


async def test_old_global_button_still_works(tg: Bot) -> None:
    await tg.start()
    my = tg.button("Мои записи")
    await tg.press("Записаться", "К мастеру")
    await tg.send(Press(my))
    assert tg.state().step == Step.MY


@pytest.mark.parametrize("payload", ["", "@", "zzz", "b:1@x", "unknown:1@{nonce}", "b:x@{nonce}"])
async def test_garbage_payloads_are_stale(tg: Bot, payload: str) -> None:
    await tg.start()
    await tg.press("Записаться", "К мастеру")
    screen = await tg.send(Press(payload.format(nonce=tg.state().nonce)))
    assert screen.text.startswith("Эти кнопки устарели.")
    assert tg.state().step == Step.BARBER


@pytest.mark.parametrize(
    ("step_payload", "step"),
    [("d:20200101", Step.DAY), ("t:2026120", Step.TIME), ("r:never", Step.RANGE)],
)
async def test_bad_arguments_are_stale(tg: Bot, step_payload: str, step: Step) -> None:
    await tg.start()
    await tg.press("Записаться", "Ближайшее окно" if step == Step.RANGE else "К мастеру")
    if step != Step.RANGE:
        await tg.press("Артём")
    await tg.press("Стрижка")
    if step == Step.TIME:
        await tg.press("Завтра")
    screen = await tg.send(Press(f"{step_payload}@{tg.state().nonce}"))
    assert screen.text.startswith("Эти кнопки устарели.")
    assert tg.state().step == step


async def test_bad_part_is_stale(tg: Bot) -> None:
    await tg.start()
    await tg.press("Записаться", "Ближайшее окно", "Стрижка", "Завтра")
    await tg.send(Press(f"p:night@{tg.state().nonce}"))
    assert tg.state().step == Step.PART


async def test_deactivated_barber_is_explained(tg: Bot) -> None:
    await tg.start()
    await tg.press("Записаться", "К мастеру")
    await tg.send(Press(f"b:999@{tg.state().nonce}"))
    assert tg.text.startswith("Мастер не найден.")
    assert tg.state().step == Step.MENU


async def test_back_walks_the_specific_barber_path(tg: Bot) -> None:
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Стрижка", "Завтра", "12:00", "Записаться")
    steps = []
    for _ in range(7):
        await tg.press("Назад")
        steps.append(tg.state().step)
    assert steps == [
        Step.CONFIRM,
        Step.TIME,
        Step.DAY,
        Step.SERVICE,
        Step.BARBER,
        Step.MODE,
        Step.MENU,
    ]


async def test_back_walks_the_nearest_path(tg: Bot) -> None:
    await tg.start()
    await tg.press("Записаться", "Ближайшее окно", "Стрижка", "Завтра", "Утро")
    await tg.press(tg.labels()[0])
    steps = []
    for _ in range(6):
        await tg.press("Назад")
        steps.append(tg.state().step)
    assert steps == [Step.NEAREST, Step.PART, Step.RANGE, Step.SERVICE, Step.MODE, Step.MENU]


async def test_home_from_anywhere_and_back_from_contacts(tg: Bot) -> None:
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "В начало")
    assert tg.state().step == Step.MENU
    assert tg.state().draft.barber_id is None
    await tg.press("Контакты", "Записаться")
    assert tg.state().step == Step.MODE


async def test_done_screen_links_to_my_bookings(tg: Bot, store: Store) -> None:
    link(store, tg)
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Стрижка", "Завтра", "12:00", "Записаться")
    assert "Москва, ул. Покровка, 17, м. Чистые пруды" in tg.text
    await tg.press("Мои записи")
    assert tg.labels()[0] == "Завтра 12:00, Стрижка"


async def test_no_days_when_barber_never_works(tg: Bot, store: Store) -> None:
    artem = next(b.id for b in store.barbers.values() if b.name == "Артём")
    store.weekly[artem] = []
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Стрижка")
    assert tg.text.endswith("В ближайшие две недели свободного времени нет.")
    assert tg.labels() == ["Назад", "В начало"]


async def test_day_without_time_left(tg: Bot, store: Store) -> None:
    await tg.start()
    await tg.press("Записаться", "К мастеру", "Артём", "Стрижка", "Завтра")
    artem = next(b.id for b in store.barbers.values() if b.name == "Артём")
    store.weekly[artem] = []
    await tg.type("?")
    assert tg.text.endswith("На этот день свободного времени не осталось.")


async def test_first_free_text_opens_menu_without_scolding(vk: Bot) -> None:
    first = await vk.type("привет")
    assert "Выберите вариант кнопкой" not in first.text
    assert "Записаться" in vk.labels()
    again = await vk.type("привет")
    assert again.text.startswith("Выберите вариант кнопкой.")
