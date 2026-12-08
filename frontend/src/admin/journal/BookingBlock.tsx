import type { CSSProperties } from "react";

import { formatTime } from "../../shared/format";
import type { PlacedBooking } from "./layout";
import { BLOCK_LABEL } from "./statusLabels";

export const ROW_PX = 20;

interface BookingBlockProps {
  placed: PlacedBooking;
  selected: boolean;
  onSelect: (id: number) => void;
}

export function BookingBlock({ placed, selected, onSelect }: BookingBlockProps) {
  const { booking, top, span, lane, lanes } = placed;
  const label = BLOCK_LABEL[booking.status];
  const time = `${formatTime(booking.start)}–${formatTime(booking.end)}`;
  const style: CSSProperties = {
    top: top * ROW_PX,
    height: span * ROW_PX,
    left: `${String((lane / lanes) * 100)}%`,
    width: `${String(100 / lanes)}%`,
  };
  return (
    <button
      type="button"
      className={`jr-booking jr-booking--${booking.status}${span <= 2 ? " jr-booking--short" : ""}`}
      style={style}
      aria-pressed={selected}
      aria-label={[time, booking.client.name, booking.service.name, label]
        .filter(Boolean)
        .join(", ")}
      onClick={() => {
        onSelect(booking.id);
      }}
    >
      <span className="jr-booking__time num">{time}</span>
      <span className="jr-booking__client">{booking.client.name}</span>
      <span className="jr-booking__service">{booking.service.name}</span>
      {label && <span className="jr-booking__status">{label}</span>}
    </button>
  );
}
