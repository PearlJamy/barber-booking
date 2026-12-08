from barber.application.ports import PasswordHasher, UnitOfWork
from barber.domain.errors import BadCredentialsError, NotAuthenticatedError
from barber.domain.staff import StaffUser

# Verified when the login is unknown, so both failure paths take the same time.
_DUMMY_HASH = "scrypt$16384$8$1$AAAAAAAAAAAAAAAAAAAAAA==$" + "A" * 88


class StaffAuth:
    def __init__(self, uow: UnitOfWork, hasher: PasswordHasher) -> None:
        self._uow = uow
        self._hasher = hasher

    async def login(self, login: str, password: str) -> StaffUser:
        account = await self._uow.staff.by_login(login.strip().lower())
        if account is None:
            self._hasher.verify(password, _DUMMY_HASH)
            raise BadCredentialsError
        if not self._hasher.verify(password, account.password_hash) or not account.active:
            raise BadCredentialsError
        return account.user

    async def current(self, user_id: int | None) -> StaffUser:
        user = await self._uow.staff.get(user_id) if user_id is not None else None
        if user is None:
            raise NotAuthenticatedError
        return user
