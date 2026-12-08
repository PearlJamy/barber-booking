import type { BookingStatus } from "../../api/types";

/** Short labels printed on journal blocks; confirmed bookings carry none. */
export const BLOCK_LABEL: Record<BookingStatus, string | null> = {
  confirmed: null,
  completed: "пришёл",
  no_show: "не пришёл",
  cancelled: "отменено",
};
