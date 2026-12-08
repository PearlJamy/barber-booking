import type { Stats } from "../../api/types";
import { addDays } from "../../shared/format";

/** Weighted mean utilization across barbers, in percent. */
export function averageUtilization(utilization: Stats["utilization"]): number | null {
  const working = utilization.reduce((sum, u) => sum + u.working_min, 0);
  if (working === 0) return null;
  const booked = utilization.reduce((sum, u) => sum + u.booked_min, 0);
  return Math.round((booked / working) * 100);
}

const NNBSP = "\u202f";
const decimal = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 1 });

/** "72 %" for a value already in percent. */
export function formatPercent(value: number): string {
  return `${decimal.format(value)}${NNBSP}%`;
}

/** "8,5 %" for a 0..1 rate. */
export function percent(rate: number): string {
  return formatPercent(rate * 100);
}

export function presetRange(days: number, until: string): { date_from: string; date_to: string } {
  return { date_from: addDays(until, -(days - 1)), date_to: until };
}

export function rangeLength(from: string, to: string): number {
  const ms = Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`);
  return Math.round(ms / 86_400_000) + 1;
}

/** The day to highlight: today when it is in the range, otherwise the last day. */
export function highlightDay(byDay: { date: string }[], today: string): string | null {
  if (byDay.some((d) => d.date === today)) return today;
  return byDay.at(-1)?.date ?? null;
}
