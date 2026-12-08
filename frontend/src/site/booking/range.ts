import { addDays } from "../../shared/format";

export type DayPreset = "today" | "tomorrow" | "weekend" | "custom";
export type DayPart = "any" | "morning" | "day" | "evening";

export interface DateRange {
  preset: DayPreset;
  from: string;
  to: string;
  part: DayPart;
}

export const DAY_PRESETS: { id: Exclude<DayPreset, "custom">; label: string }[] = [
  { id: "today", label: "Сегодня" },
  { id: "tomorrow", label: "Завтра" },
  { id: "weekend", label: "Выходные" },
];

export const DAY_PARTS: { id: DayPart; label: string; from?: string; to?: string }[] = [
  { id: "any", label: "Любое время" },
  { id: "morning", label: "Утро", from: "10:00", to: "13:00" },
  { id: "day", label: "День", from: "13:00", to: "17:00" },
  { id: "evening", label: "Вечер", from: "17:00", to: "22:00" },
];

const SATURDAY = 6;
const SUNDAY = 0;

function weekday(date: string): number {
  return new Date(`${date}T00:00:00Z`).getUTCDay();
}

export function presetDates(
  preset: Exclude<DayPreset, "custom">,
  today: string,
): Pick<DateRange, "from" | "to"> {
  if (preset === "today") return { from: today, to: today };
  if (preset === "tomorrow") {
    const tomorrow = addDays(today, 1);
    return { from: tomorrow, to: tomorrow };
  }
  const day = weekday(today);
  if (day === SUNDAY) return { from: today, to: today };
  const saturday = addDays(today, SATURDAY - day);
  return { from: saturday, to: addDays(saturday, 1) };
}

export function defaultRange(today: string): DateRange {
  return { preset: "today", ...presetDates("today", today), part: "any" };
}

export function customRange(range: DateRange, from: string, to: string): DateRange {
  return { ...range, preset: "custom", from, to: to < from ? from : to };
}

export function widenRange(range: DateRange): DateRange {
  return { ...range, preset: "custom", to: addDays(range.to, 1) };
}

export function partHours(part: DayPart): { time_from?: string; time_to?: string } {
  const found = DAY_PARTS.find((p) => p.id === part);
  return found?.from && found.to ? { time_from: found.from, time_to: found.to } : {};
}
