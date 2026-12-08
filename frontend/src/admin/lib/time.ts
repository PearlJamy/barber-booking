import { dateKey, formatTime } from "../../shared/format";

/** Fixed UTC offset of the shop (Moscow has no daylight saving time). */
export const SHOP_OFFSET = "+03:00";

const HHMM = /^(\d{2}):(\d{2})/;

export function minutesFromHHMM(value: string): number {
  const match = HHMM.exec(value);
  if (!match) return Number.NaN;
  return Number(match[1]) * 60 + Number(match[2]);
}

/** Minutes since shop midnight for an ISO instant or a bare "HH:MM". */
export function minuteOfDay(value: string): number {
  return value.includes("T") ? minutesFromHHMM(formatTime(value)) : minutesFromHHMM(value);
}

export function hhmm(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

/** ISO instant for a shop-local date and "HH:MM". */
export function shopInstant(date: string, time: string): string {
  return `${date}T${time}:00${SHOP_OFFSET}`;
}

export function today(): string {
  return dateKey(new Date());
}

export function nowMinute(): number {
  return minuteOfDay(new Date().toISOString());
}

const longDayFmt = new Intl.DateTimeFormat("ru-RU", {
  timeZone: "UTC",
  weekday: "long",
  day: "numeric",
  month: "long",
});

/** "понедельник, 8 декабря" for a "YYYY-MM-DD" date. */
export function formatLongDay(date: string): string {
  return longDayFmt.format(new Date(`${date}T00:00:00Z`));
}

export const WEEKDAYS = [
  "Понедельник",
  "Вторник",
  "Среда",
  "Четверг",
  "Пятница",
  "Суббота",
  "Воскресенье",
] as const;
