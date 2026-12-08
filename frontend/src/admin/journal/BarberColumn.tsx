import type { JournalBooking } from "../../api/types";
import { BookingBlock, ROW_PX } from "./BookingBlock";
import { hourMarks, offSpans, placeBookings, toRows, type Frame } from "./layout";

interface BarberColumnProps {
  frame: Frame;
  intervals: { start: string; end: string }[];
  bookings: JournalBooking[];
  selectedId: number | null;
  onSelect: (id: number) => void;
}

export function BarberColumn({
  frame,
  intervals,
  bookings,
  selectedId,
  onSelect,
}: BarberColumnProps) {
  return (
    <div className="jr-column" style={{ height: frame.rows * ROW_PX }}>
      {hourMarks(frame).map((minute) => (
        <div
          key={minute}
          className="jr-hour"
          style={{ top: toRows(frame, { start: minute, end: minute }).top * ROW_PX }}
        />
      ))}
      {offSpans(frame, intervals).map((span) => {
        const rows = toRows(frame, span);
        return (
          <div
            key={span.start}
            className="jr-off"
            style={{ top: rows.top * ROW_PX, height: rows.span * ROW_PX }}
          />
        );
      })}
      {placeBookings(frame, bookings).map((placed) => (
        <BookingBlock
          key={placed.booking.id}
          placed={placed}
          selected={placed.booking.id === selectedId}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
}
