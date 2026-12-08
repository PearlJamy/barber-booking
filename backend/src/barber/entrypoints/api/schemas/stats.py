from datetime import date

from pydantic import BaseModel, ConfigDict

from barber.application.stats import Report
from barber.domain.booking import BookingStatus, Channel
from barber.entrypoints.api.schemas.public import BarberRefOut


class Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class DayAmount(Model):
    date: date
    amount: int


class RevenueOut(Model):
    total: int
    previous_total: int
    by_day: list[DayAmount]


class BookingCounts(Model):
    total: int
    completed: int
    cancelled: int
    no_show: int


class UtilizationOut(Model):
    barber: BarberRefOut
    percent: float
    booked_min: int
    working_min: int


class ChannelCount(Model):
    channel: Channel
    count: int


class TopServiceOut(Model):
    service_id: int
    name: str
    count: int
    revenue: int


class ClientsOut(Model):
    new: int
    returning: int


class StatsOut(Model):
    date_from: date
    date_to: date
    revenue: RevenueOut
    bookings: BookingCounts
    no_show_rate: float
    utilization: list[UtilizationOut]
    channels: list[ChannelCount]
    top_services: list[TopServiceOut]
    clients: ClientsOut

    @classmethod
    def of(cls, r: Report) -> "StatsOut":
        return cls(
            date_from=r.date_from,
            date_to=r.date_to,
            revenue=RevenueOut(
                total=r.revenue,
                previous_total=r.previous_revenue,
                by_day=[DayAmount(date=d, amount=a) for d, a in r.revenue_by_day],
            ),
            bookings=BookingCounts(
                total=r.statuses.total(),
                completed=r.statuses[BookingStatus.COMPLETED],
                cancelled=r.statuses[BookingStatus.CANCELLED],
                no_show=r.statuses[BookingStatus.NO_SHOW],
            ),
            no_show_rate=r.no_show_rate,
            utilization=[
                UtilizationOut(
                    barber=BarberRefOut.of(u.barber),
                    percent=u.percent,
                    booked_min=u.booked_min,
                    working_min=u.working_min,
                )
                for u in r.utilization
            ],
            channels=[ChannelCount(channel=c, count=n) for c, n in r.channels.most_common()],
            top_services=[
                TopServiceOut(
                    service_id=t.service_id, name=t.name, count=t.count, revenue=t.revenue
                )
                for t in r.top_services
            ],
            clients=ClientsOut(new=r.new_clients, returning=r.returning_clients),
        )
