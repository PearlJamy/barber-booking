import re
from dataclasses import dataclass
from datetime import datetime

from barber.domain.errors import InvalidPhoneError

_DIGITS = re.compile(r"\D")
_PHONE_LEN = 11


def normalize_phone(raw: str) -> str:
    """Russian mobile number as +7XXXXXXXXXX."""
    digits = _DIGITS.sub("", raw)
    if len(digits) == _PHONE_LEN - 1:
        digits = "7" + digits
    if len(digits) == _PHONE_LEN and digits[0] == "8":
        digits = "7" + digits[1:]
    if len(digits) != _PHONE_LEN or digits[0] != "7":
        raise InvalidPhoneError
    return "+" + digits


@dataclass(frozen=True, slots=True)
class Client:
    id: int
    name: str
    phone: str
    created_at: datetime | None = None
