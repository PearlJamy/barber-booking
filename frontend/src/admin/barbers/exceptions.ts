import type { NewScheduleException } from "../../api/adminTypes";
import type { ExceptionKind, ScheduleException } from "../../api/types";
import { formatDay } from "../../shared/format";
import { minutesFromHHMM } from "../lib/time";

export const KIND_LABEL: Record<ExceptionKind, string> = {
  day_off: "Выходной",
  vacation: "Отпуск",
  break: "Перерыв",
  extra_hours: "Доп. часы",
};

/** Kinds that need a time window; the rest cover whole days. */
export const TIMED: ReadonlySet<ExceptionKind> = new Set<ExceptionKind>(["break", "extra_hours"]);

export function formatDates(item: Pick<ScheduleException, "date_from" | "date_to">): string {
  return item.date_from === item.date_to
    ? formatDay(item.date_from)
    : `${formatDay(item.date_from)} – ${formatDay(item.date_to)}`;
}

export function formatHours(item: Pick<ScheduleException, "start_time" | "end_time">): string {
  return item.start_time && item.end_time ? `${item.start_time}–${item.end_time}` : "весь день";
}

export function exceptionError(draft: NewScheduleException): string | null {
  if (!draft.date_from || !draft.date_to) return "Укажите даты.";
  if (draft.date_to < draft.date_from) return "Дата окончания раньше даты начала.";
  if (!TIMED.has(draft.kind)) return null;
  if (!draft.start_time || !draft.end_time) return "Укажите время.";
  return minutesFromHHMM(draft.end_time) > minutesFromHHMM(draft.start_time)
    ? null
    : "Конец должен быть позже начала.";
}

/** Drops the time window for whole-day kinds before sending. */
export function normalizeException(draft: NewScheduleException): NewScheduleException {
  return TIMED.has(draft.kind)
    ? { ...draft, note: draft.note.trim() }
    : { ...draft, start_time: null, end_time: null, note: draft.note.trim() };
}
