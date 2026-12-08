import type { WeeklyShift } from "../../api/types";
import { minutesFromHHMM } from "../lib/time";

export interface DayRow {
  on: boolean;
  start: string;
  end: string;
}

const DEFAULT_DAY = { start: "10:00", end: "20:00" };

/** Seven editable rows (Monday first) from the stored weekly template. */
export function toRows(weekly: WeeklyShift[]): DayRow[] {
  return Array.from({ length: 7 }, (_, weekday) => {
    const shift = weekly.find((s) => s.weekday === weekday);
    return shift ? { on: true, start: shift.start, end: shift.end } : { on: false, ...DEFAULT_DAY };
  });
}

export function rowError(row: DayRow): string | null {
  if (!row.on) return null;
  if (!row.start || !row.end) return "Укажите начало и конец смены.";
  return minutesFromHHMM(row.end) > minutesFromHHMM(row.start)
    ? null
    : "Конец смены должен быть позже начала.";
}

export function toWeekly(rows: DayRow[]): WeeklyShift[] {
  return rows.flatMap((row, weekday) =>
    row.on ? [{ weekday, start: row.start, end: row.end }] : [],
  );
}
