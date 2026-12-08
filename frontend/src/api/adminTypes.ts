import type { BarberLevel, BookingStatus, ScheduleException, WeeklyShift } from "./types";

export interface LoginBody {
  login: string;
  password: string;
}

export interface NewStaffBooking {
  service_id: number;
  barber_id: number;
  start: string;
  client_name: string;
  client_phone: string;
  comment: string;
}

export type StaffStatusChange = Exclude<BookingStatus, "confirmed">;

export interface NewBarberBody {
  name: string;
  slug: string;
  level: BarberLevel;
  bio: string;
}

export interface BarberPatch {
  name?: string;
  level?: BarberLevel;
  bio?: string;
  active?: boolean;
}

export interface WeeklyBody {
  weekly: WeeklyShift[];
}

export type NewScheduleException = Omit<ScheduleException, "id">;

export interface ServicePatch {
  name?: string;
  description?: string;
  duration_min?: number;
  base_price?: number;
  active?: boolean;
}

export interface StatsRange {
  date_from: string;
  date_to: string;
}
