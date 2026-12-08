from dataclasses import dataclass
from enum import StrEnum

from barber.domain.errors import ForbiddenError


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    BARBER = "barber"


class Permission(StrEnum):
    JOURNAL_ALL = "journal:all"
    BOOKINGS_CREATE = "bookings:create"
    BOOKINGS_OUTCOME = "bookings:outcome"
    BARBERS_READ = "barbers:read"
    BARBERS_EDIT = "barbers:edit"
    SCHEDULE_EDIT = "schedule:edit"
    PRICING_READ = "pricing:read"
    PRICING_EDIT = "pricing:edit"
    STATS_READ = "stats:read"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.OWNER: frozenset(Permission),
    Role.ADMIN: frozenset(Permission) - {Permission.BARBERS_EDIT, Permission.PRICING_EDIT},
    Role.BARBER: frozenset({Permission.BOOKINGS_OUTCOME}),
}


@dataclass(frozen=True, slots=True)
class StaffUser:
    id: int
    login: str
    name: str
    role: Role
    barber_id: int | None = None

    def can(self, permission: Permission) -> bool:
        return permission in ROLE_PERMISSIONS[self.role]

    def require(self, permission: Permission) -> None:
        if not self.can(permission):
            raise ForbiddenError

    def require_barber_scope(self, barber_id: int) -> None:
        """Owners and admins see everyone; a barber sees only their own records."""
        if not self.can(Permission.JOURNAL_ALL) and self.barber_id != barber_id:
            raise ForbiddenError
