import type { Booking } from "../../api/types";

export function splitBookings(bookings: Booking[], now: number) {
  const isUpcoming = (b: Booking) => b.status === "confirmed" && Date.parse(b.end) > now;
  return { upcoming: bookings.filter(isUpcoming), past: bookings.filter((b) => !isUpcoming(b)) };
}
