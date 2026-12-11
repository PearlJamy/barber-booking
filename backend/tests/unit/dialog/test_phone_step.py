"""The phone step: a contact button where the messenger has one, and a typed number everywhere."""

import pytest

from barber.application.dialog.state import Step
from barber.domain.booking import Channel
from tests.fakes import Store
from tests.unit.dialog.conftest import PHONE, Bot

TYPED = ["+7 916 123-45-67", "8 (916) 123-45-67", "89161234567", "9161234567", "+7-916-123-4567"]


async def _to_phone_step(bot: Bot) -> None:
    await bot.start()
    await bot.press("Записаться", "К мастеру", "Егор", "Борода", "Завтра", "10:00", "Записаться")
    assert bot.state().step == Step.PHONE


@pytest.mark.parametrize("bot_name", ["tg", "max_bot"])
async def test_contact_button_screen_offers_typing_too(
    bot_name: str, request: pytest.FixtureRequest
) -> None:
    bot: Bot = request.getfixturevalue(bot_name)
    await _to_phone_step(bot)
    assert bot.screen.request_contact
    assert "«Поделиться контактом» или введите номер вручную" in bot.screen.text


@pytest.mark.parametrize("bot_name", ["tg", "max_bot", "vk"])
@pytest.mark.parametrize("typed", TYPED)
async def test_typed_phone_books_on_every_channel(
    bot_name: str, typed: str, request: pytest.FixtureRequest, store: Store
) -> None:
    bot: Bot = request.getfixturevalue(bot_name)
    await _to_phone_step(bot)
    done = await bot.type(typed)
    assert done.text.startswith("Вы записаны.")
    assert bot.state().step == Step.DONE
    assert done.remove_keyboard == bot.profile.contact_button
    (client,) = store.clients.values()
    assert client.phone == PHONE
    assert store.accounts == {(bot.profile.channel, bot.chat.user_id): client.id}
    (booking,) = store.bookings.values()
    assert booking.channel == bot.profile.channel


@pytest.mark.parametrize("bot_name", ["tg", "max_bot"])
@pytest.mark.parametrize("typed", ["12345", "привет", "+1 212 555-01-23", "8916123456789"])
async def test_bad_typed_phone_explains_and_keeps_the_step(
    bot_name: str, typed: str, request: pytest.FixtureRequest, store: Store
) -> None:
    bot: Bot = request.getfixturevalue(bot_name)
    await _to_phone_step(bot)
    screen = await bot.type(typed)
    assert screen.text.startswith("Не получилось распознать номер.")
    assert "+7 и 10 цифр" in screen.text
    assert "Или нажмите кнопку «Поделиться контактом»." in screen.text
    assert screen.request_contact
    assert bot.state().step == Step.PHONE
    assert not store.clients
    assert not store.bookings


async def test_typed_phone_links_telegram_chat_for_my_bookings(tg: Bot, store: Store) -> None:
    await tg.start()
    await tg.press("Мои записи", "Указать телефон")
    screen = await tg.type(PHONE)
    assert tg.state().step == Step.MY
    assert screen.remove_keyboard
    assert store.accounts == {(Channel.TELEGRAM, "100"): next(iter(store.clients))}
