// Wire types of the backend API. Times are ISO 8601 with offset, money is whole roubles.

export type BarberLevel = "junior" | "middle" | "top";
export type Channel = "web" | "telegram" | "vk" | "max" | "admin";
export type BookingStatus = "confirmed" | "completed" | "cancelled" | "no_show";
export type StaffRole = "owner" | "admin" | "barber";

export interface Shop {
  name: string;
  address: string;
  metro: string;
  phone: string;
  timezone: string;
  opens_at: string;
  closes_at: string;
  cancel_cutoff_hours: number;
  booking_horizon_days: number;
}

export interface Barber {
  id: number;
  slug: string;
  name: string;
  level: BarberLevel;
  bio: string;
  photo_url: string | null;
  next_free_at: string | null;
}

export interface Service {
  id: number;
  slug: string;
  name: string;
  description: string;
  duration_min: number;
  price_from: number;
  price_to: number;
  /** Exact price when the list was requested for one barber. */
  price: number | null;
}

export interface DayAvailability {
  date: string;
  has_slots: boolean;
}

export interface Slot {
  start: string;
  end: string;
  barber_ids: number[];
}

export interface BarberRef {
  id: number;
  name: string;
  level: BarberLevel;
}

export interface NearestSlot {
  start: string;
  end: string;
  barber: BarberRef;
  price: number;
}

export interface PhoneChallenge {
  request_id: string;
  expires_at: string;
  /** Present only in demo mode, where no SMS is sent. */
  demo_code: string | null;
}

export interface Client {
  id: number;
  name: string;
  phone: string;
}

export interface Booking {
  id: number;
  start: string;
  end: string;
  status: BookingStatus;
  channel: Channel;
  barber: BarberRef;
  service: { id: number; name: string; duration_min: number };
  price: number;
  comment: string;
  /** Last moment the client may cancel or reschedule. */
  changeable_until: string;
}

export interface NewBooking {
  service_id: number;
  /** null lets the shop pick a free barber. */
  barber_id: number | null;
  start: string;
  comment: string;
}

export interface StaffUser {
  id: number;
  login: string;
  name: string;
  role: StaffRole;
  barber_id: number | null;
}

export interface DemoAccount {
  login: string;
  password: string;
  role: StaffRole;
  name: string;
}

export interface JournalBooking {
  id: number;
  barber_id: number;
  start: string;
  end: string;
  status: BookingStatus;
  channel: Channel;
  client: { id: number; name: string; phone: string };
  service: { id: number; name: string };
  price: number;
  comment: string;
}

export interface Journal {
  date: string;
  barbers: BarberRef[];
  working: { barber_id: number; intervals: { start: string; end: string }[] }[];
  bookings: JournalBooking[];
}

export interface AdminBarber {
  id: number;
  slug: string;
  name: string;
  level: BarberLevel;
  bio: string;
  photo_url: string | null;
  active: boolean;
}

export interface WeeklyShift {
  /** 0 = Monday. */
  weekday: number;
  start: string;
  end: string;
}

export type ExceptionKind = "day_off" | "vacation" | "break" | "extra_hours";

export interface ScheduleException {
  id: number;
  kind: ExceptionKind;
  date_from: string;
  date_to: string;
  /** "HH:MM"; null means the whole day. */
  start_time: string | null;
  end_time: string | null;
  note: string;
}

export interface BarberSchedule {
  weekly: WeeklyShift[];
  exceptions: ScheduleException[];
}

export interface LevelRate {
  level: BarberLevel;
  multiplier: number;
}

export interface AdminService {
  id: number;
  slug: string;
  name: string;
  description: string;
  duration_min: number;
  base_price: number;
  active: boolean;
  prices: Record<BarberLevel, number>;
}

export interface PriceOverride {
  barber_id: number;
  service_id: number;
  price: number;
}

export interface Pricing {
  levels: LevelRate[];
  services: AdminService[];
  overrides: PriceOverride[];
}

export interface Stats {
  date_from: string;
  date_to: string;
  revenue: { total: number; previous_total: number; by_day: { date: string; amount: number }[] };
  bookings: { total: number; completed: number; cancelled: number; no_show: number };
  no_show_rate: number;
  utilization: { barber: BarberRef; percent: number; booked_min: number; working_min: number }[];
  channels: { channel: Channel; count: number }[];
  top_services: { service_id: number; name: string; count: number; revenue: number }[];
  clients: { new: number; returning: number };
}
