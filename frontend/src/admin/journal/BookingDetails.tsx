import type { ReactNode } from "react";

import type { JournalBooking } from "../../api/types";
import {
  CHANNEL_LABEL,
  formatDay,
  formatPhone,
  formatPrice,
  formatTime,
  STATUS_LABEL,
  dateKey,
} from "../../shared/format";
import { StatusActions } from "./StatusActions";

export function BookingDetails({ booking }: { booking: JournalBooking }) {
  const rows: [string, ReactNode][] = [
    [
      "Время",
      `${formatDay(dateKey(booking.start))}, ${formatTime(booking.start)}–${formatTime(booking.end)}`,
    ],
    [
      "Телефон",
      <a key="phone" href={`tel:${booking.client.phone}`}>
        {formatPhone(booking.client.phone)}
      </a>,
    ],
    ["Услуга", booking.service.name],
    ["Стоимость", formatPrice(booking.price)],
    ["Канал", CHANNEL_LABEL[booking.channel]],
    ["Комментарий", booking.comment || "—"],
    ["Статус", STATUS_LABEL[booking.status]],
  ];
  return (
    <>
      <p className="panel__lead">{booking.client.name}</p>
      <dl className="details">
        {rows.map(([term, value]) => (
          <div key={term} className="details__row">
            <dt>{term}</dt>
            <dd className={term === "Стоимость" || term === "Время" ? "num" : undefined}>
              {value}
            </dd>
          </div>
        ))}
      </dl>
      <StatusActions key={`${String(booking.id)}-${booking.status}`} booking={booking} />
    </>
  );
}
