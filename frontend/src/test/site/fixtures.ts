import type {
  Barber,
  Booking,
  Client,
  DayAvailability,
  NearestSlot,
  Service,
  Shop,
  Slot,
} from "../../api/types";
import { formatPrice } from "../../shared/format";

/** Thursday morning in Moscow; tests pin the clock here. */
export const NOW = new Date("2026-12-10T09:00:00+03:00");
export const TODAY = "2026-12-10";
export const DAY = "2026-12-11";

export const shop: Shop = {
  name: "БарберПлюс",
  address: "ул. Покровка, 12",
  metro: "Китай-город",
  phone: "+74951234567",
  timezone: "Europe/Moscow",
  opens_at: "10:00",
  closes_at: "22:00",
  cancel_cutoff_hours: 2,
  booking_horizon_days: 14,
};

export const barbers: Barber[] = [
  {
    id: 1,
    slug: "artem",
    name: "Артём",
    level: "middle",
    bio: "",
    photo_url: null,
    next_free_at: "2026-12-10T11:30:00+03:00",
  },
  {
    id: 2,
    slug: "oleg",
    name: "Олег Петров",
    level: "top",
    bio: "",
    photo_url: "/photos/oleg.jpg",
    next_free_at: null,
  },
];

const LEVEL_PRICE: Record<number, number> = { 1: 2600, 2: 3200 };

export const haircut: Service = {
  id: 10,
  slug: "haircut",
  name: "Мужская стрижка",
  description: "",
  duration_min: 60,
  price_from: 2000,
  price_to: 3200,
  price: null,
};

export const beard: Service = {
  id: 11,
  slug: "beard",
  name: "Борода",
  description: "",
  duration_min: 30,
  price_from: 1500,
  price_to: 2200,
  price: null,
};

export const services: Service[] = [haircut, beard];

export function servicesFor(barberId: number | null): Service[] {
  if (barberId === null) return services;
  const haircut = LEVEL_PRICE[barberId] ?? 2000;
  return services.map((s) => ({ ...s, price: s.id === 10 ? haircut : haircut - 1000 }));
}

export const days: DayAvailability[] = Array.from({ length: 14 }, (_, i) => {
  const date = new Date(Date.UTC(2026, 11, 10 + i)).toISOString().slice(0, 10);
  return { date, has_slots: date !== "2026-12-14" };
});

export const slots: Slot[] = [
  { start: `${DAY}T11:00:00+03:00`, end: `${DAY}T12:00:00+03:00`, barber_ids: [1, 2] },
  { start: `${DAY}T11:30:00+03:00`, end: `${DAY}T12:30:00+03:00`, barber_ids: [2] },
];

export const nearest: NearestSlot[] = [
  {
    start: `${TODAY}T11:30:00+03:00`,
    end: `${TODAY}T12:30:00+03:00`,
    barber: { id: 1, name: "Артём", level: "middle" },
    price: 2600,
  },
  {
    start: `${DAY}T15:00:00+03:00`,
    end: `${DAY}T16:00:00+03:00`,
    barber: { id: 2, name: "Олег Петров", level: "top" },
    price: 3200,
  },
];

export const client: Client = { id: 7, name: "Иван", phone: "+79991234567" };

export function makeBooking(patch: Partial<Booking> = {}): Booking {
  return {
    id: 501,
    start: `${DAY}T11:00:00+03:00`,
    end: `${DAY}T12:00:00+03:00`,
    status: "confirmed",
    channel: "web",
    barber: { id: 1, name: "Артём", level: "middle" },
    service: { id: 10, name: "Мужская стрижка", duration_min: 60 },
    price: 2600,
    comment: "",
    changeable_until: `${DAY}T09:00:00+03:00`,
    ...patch,
  };
}

/** A price as Testing Library sees it: its default normalizer turns narrow spaces into plain ones. */
export function priceText(value: number): string {
  return formatPrice(value).replace(/\s+/g, " ");
}
