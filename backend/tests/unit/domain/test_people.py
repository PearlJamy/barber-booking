import pytest

from barber.domain.clients import normalize_phone
from barber.domain.errors import ForbiddenError, InvalidPhoneError
from barber.domain.staff import Permission, Role, StaffUser


@pytest.mark.parametrize(
    "raw", ["+7 (999) 123-45-67", "89991234567", "9991234567", "7 999 123 45 67"]
)
def test_phone_normalisation(raw: str) -> None:
    assert normalize_phone(raw) == "+79991234567"


@pytest.mark.parametrize("raw", ["12345", "+1 999 123 45 67", "+7999123456789"])
def test_invalid_phone(raw: str) -> None:
    with pytest.raises(InvalidPhoneError):
        normalize_phone(raw)


OWNER = StaffUser(1, "owner", "Владелец", Role.OWNER)
ADMIN = StaffUser(2, "admin", "Админ", Role.ADMIN)
BARBER = StaffUser(3, "artem", "Артём", Role.BARBER, barber_id=7)


def test_role_permissions() -> None:
    assert OWNER.can(Permission.PRICING_EDIT)
    assert ADMIN.can(Permission.STATS_READ)
    assert not ADMIN.can(Permission.PRICING_EDIT)
    assert BARBER.can(Permission.BOOKINGS_OUTCOME)
    assert not BARBER.can(Permission.STATS_READ)
    with pytest.raises(ForbiddenError):
        BARBER.require(Permission.JOURNAL_ALL)


def test_barber_sees_only_own_records() -> None:
    BARBER.require_barber_scope(7)
    ADMIN.require_barber_scope(7)
    with pytest.raises(ForbiddenError):
        BARBER.require_barber_scope(8)
