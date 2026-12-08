import type { Barber, Service } from "../../api/types";
import { formatPrice, formatPriceRange } from "../../shared/format";
import type { BookingState } from "./state";

export function barberLabel(state: BookingState, barbers: readonly Barber[]): string {
  const barber = barbers.find((b) => b.id === state.barberId);
  if (barber) return barber.name;
  if (state.mode === "any_barber_at_time") return "любой свободный";
  return "не выбран";
}

export function totalLabel(state: BookingState, service: Service | undefined): string | null {
  if (state.time?.price != null) return formatPrice(state.time.price);
  return service ? servicePrice(service) : null;
}

/** Barber whose exact prices apply; null means the price range across all barbers. */
export function priceBarberId(state: BookingState): number | null {
  return state.mode === "any_slot_in_range" ? null : state.barberId;
}

export function servicePrice(service: Service): string {
  return service.price === null
    ? formatPriceRange(service.price_from, service.price_to)
    : formatPrice(service.price);
}
