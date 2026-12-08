import type { BarberLevel, BookingStatus, Channel } from "../api/types";

export const SHOP_TZ = "Europe/Moscow";
const NNBSP = "\u202f";

function group(value: number): string {
  return Math.round(value)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, NNBSP);
}

export function formatPrice(value: number): string {
  return `${group(value)}${NNBSP}₽`;
}

export function formatPriceRange(from: number, to: number): string {
  return from === to ? formatPrice(from) : `${group(from)}–${group(to)}${NNBSP}₽`;
}

export function formatDuration(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${String(m)} мин`;
  return m === 0 ? `${String(h)} ч` : `${String(h)} ч ${String(m)} мин`;
}

const timeFmt = new Intl.DateTimeFormat("ru-RU", {
  timeZone: SHOP_TZ,
  hour: "2-digit",
  minute: "2-digit",
});
const weekdayFmt = new Intl.DateTimeFormat("ru-RU", { timeZone: "UTC", weekday: "short" });
const monthFmt = new Intl.DateTimeFormat("ru-RU", { timeZone: "UTC", month: "short" });
const keyFmt = new Intl.DateTimeFormat("en-CA", {
  timeZone: SHOP_TZ,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

/** "11:30" in the shop's time zone. */
export function formatTime(iso: string): string {
  return timeFmt.format(new Date(iso));
}

/** Calendar date "YYYY-MM-DD" of an instant in the shop's time zone. */
export function dateKey(iso: string | Date): string {
  return keyFmt.format(typeof iso === "string" ? new Date(iso) : iso);
}

/** "сб, 13 дек" for a "YYYY-MM-DD" date. */
export function formatDay(date: string): string {
  const d = new Date(`${date}T00:00:00Z`);
  const month = monthFmt.format(d).replace(".", "");
  return `${weekdayFmt.format(d)}, ${String(d.getUTCDate())} ${month}`;
}

/** "сб, 13 дек · 11:30" for an instant. */
export function formatDateTime(iso: string): string {
  return `${formatDay(dateKey(iso))} · ${formatTime(iso)}`;
}

export function addDays(date: string, days: number): string {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

export const LEVEL_LABEL: Record<BarberLevel, string> = {
  junior: "мастер",
  middle: "старший мастер",
  top: "арт-директор",
};

export const STATUS_LABEL: Record<BookingStatus, string> = {
  confirmed: "подтверждена",
  completed: "пришёл",
  cancelled: "отменена",
  no_show: "не пришёл",
};

export const CHANNEL_LABEL: Record<Channel, string> = {
  web: "Сайт",
  telegram: "Telegram",
  vk: "VK",
  max: "Max",
  admin: "Администратор",
};

const PHONE_DIGITS = 11;

/** Normalizes Russian phone input to "+7XXXXXXXXXX", or null when incomplete. */
export function normalizePhone(input: string): string | null {
  let digits = input.replace(/\D/g, "");
  if (digits.length === PHONE_DIGITS - 1) digits = `7${digits}`;
  if (digits.length !== PHONE_DIGITS) return null;
  if (digits.startsWith("8")) digits = `7${digits.slice(1)}`;
  return digits.startsWith("7") ? `+${digits}` : null;
}

/** "+7 999 123-45-67" */
export function formatPhone(phone: string): string {
  const d = phone.replace(/\D/g, "");
  if (d.length !== PHONE_DIGITS) return phone;
  return `+${d[0] ?? ""} ${d.slice(1, 4)} ${d.slice(4, 7)}-${d.slice(7, 9)}-${d.slice(9)}`;
}
