export interface NearestParams {
  service_id: number;
  date_from: string;
  date_to: string;
  time_from?: string;
  time_to?: string;
}

export const publicKeys = {
  shop: ["shop"] as const,
  barbers: ["barbers"] as const,
  barber: (slug: string) => ["barbers", slug] as const,
  services: (barberId: number | null) => ["services", { barberId }] as const,
  availability: ["availability"] as const,
  days: (serviceId: number | null, barberId: number | null) =>
    ["availability", "days", { serviceId, barberId }] as const,
  slots: (serviceId: number | null, date: string | null, barberId: number | null) =>
    ["availability", "slots", { serviceId, date, barberId }] as const,
  nearest: (params: NearestParams | null) => ["availability", "nearest", params] as const,
  me: ["me"] as const,
  myBookings: ["me", "bookings"] as const,
};
