import type { BarberLevel, BarberRef, Pricing } from "../../api/types";
import { LEVEL_LABEL } from "../../shared/format";

export const LEVELS = Object.keys(LEVEL_LABEL) as BarberLevel[];

/** Amount without the currency sign, for columns whose header carries «₽». */
export function formatRub(value: number): string {
  return Math.round(value)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f");
}

/** Price of a service for a barber: personal override first, then the level price. */
export function priceFor(pricing: Pricing, barber: BarberRef, serviceId: number): number | null {
  const override = pricing.overrides.find(
    (o) => o.barber_id === barber.id && o.service_id === serviceId,
  );
  if (override) return override.price;
  const service = pricing.services.find((s) => s.id === serviceId);
  return service ? service.prices[barber.level] : null;
}

/** The shop's rounding rule: base × multiplier, to the nearest 50 ₽. */
export function levelPrice(base: number, multiplier: number): number {
  return Math.round((base * multiplier) / 50) * 50;
}
