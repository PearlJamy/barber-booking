from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from barber.application.ports import Clock
from barber.domain.slots import BookingPolicy
from barber.domain.time_range import TimeRange


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class ShopContext:
    """Shop-wide settings every use case needs: time zone, booking rules and the clock."""

    tz: ZoneInfo = field(default_factory=lambda: ZoneInfo("Europe/Moscow"))
    policy: BookingPolicy = field(default_factory=BookingPolicy)
    clock: Clock = field(default_factory=SystemClock)

    def now(self) -> datetime:
        return self.clock.now().astimezone(self.tz)

    def today(self) -> date:
        return self.now().date()

    def local(self, moment: datetime) -> datetime:
        return moment.astimezone(self.tz)

    def day_window(self, first: date, last: date | None = None) -> TimeRange:
        last = last or first
        start = datetime.combine(first, time(), tzinfo=self.tz)
        end = datetime.combine(last + timedelta(days=1), time(), tzinfo=self.tz)
        return TimeRange(start, end)

    def horizon(self) -> list[date]:
        today = self.today()
        return [today + timedelta(days=i) for i in range(self.policy.horizon_days)]
