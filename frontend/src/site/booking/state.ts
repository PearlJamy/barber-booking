import type { NewBooking } from "../../api/types";
import {
  customRange,
  type DateRange,
  type DayPart,
  type DayPreset,
  defaultRange,
  presetDates,
  widenRange,
} from "./range";

export type Mode = "specific_barber" | "any_barber_at_time" | "any_slot_in_range";

export type StepId = "barber" | "service" | "day" | "time" | "who" | "range" | "list";

export interface PickedTime {
  start: string;
  end: string;
  barberIds: readonly number[];
  /** Known only when the slot came with a barber (nearest-window mode). */
  price: number | null;
}

export interface BookingState {
  today: string;
  mode: Mode;
  serviceId: number | null;
  /** Chosen barber; null in "any barber" mode means the shop assigns one. */
  barberId: number | null;
  date: string | null;
  time: PickedTime | null;
  range: DateRange;
}

type RangeAction =
  | { type: "preset"; preset: Exclude<DayPreset, "custom"> }
  | { type: "customRange"; from: string; to: string }
  | { type: "part"; part: DayPart }
  | { type: "widen" };

export type BookingAction =
  | RangeAction
  | { type: "mode"; mode: Mode }
  | { type: "barber"; barberId: number | null }
  | { type: "service"; serviceId: number }
  | { type: "day"; date: string }
  | { type: "time"; time: PickedTime }
  | { type: "clearTime" };

export function initialState(today: string, barberId: number | null = null): BookingState {
  return {
    today,
    mode: "specific_barber",
    serviceId: null,
    barberId,
    date: null,
    time: null,
    range: defaultRange(today),
  };
}

function nextRange(state: BookingState, action: RangeAction): DateRange {
  switch (action.type) {
    case "preset":
      return { ...state.range, preset: action.preset, ...presetDates(action.preset, state.today) };
    case "customRange":
      return customRange(state.range, action.from, action.to);
    case "part":
      return { ...state.range, part: action.part };
    case "widen":
      return widenRange(state.range);
  }
}

function withRange(state: BookingState, range: DateRange): BookingState {
  return { ...state, range, time: null, barberId: null };
}

function pickBarber(state: BookingState, barberId: number | null): BookingState {
  if (state.mode !== "any_barber_at_time") return { ...state, barberId, date: null, time: null };
  if (barberId !== null && !state.time?.barberIds.includes(barberId)) return state;
  return { ...state, barberId };
}

function pickTime(state: BookingState, time: PickedTime): BookingState {
  if (state.mode === "specific_barber") return { ...state, time };
  if (state.mode === "any_barber_at_time") return { ...state, time, barberId: null };
  return { ...state, time, barberId: time.barberIds[0] ?? null };
}

function pickService(state: BookingState, serviceId: number): BookingState {
  const barberId = state.mode === "specific_barber" ? state.barberId : null;
  return { ...state, serviceId, barberId, date: null, time: null };
}

export function bookingReducer(state: BookingState, action: BookingAction): BookingState {
  switch (action.type) {
    case "mode":
      if (action.mode === state.mode) return state;
      return { ...state, mode: action.mode, barberId: null, date: null, time: null };
    case "barber":
      return pickBarber(state, action.barberId);
    case "service":
      return pickService(state, action.serviceId);
    case "day":
      return { ...state, date: action.date, time: null };
    case "time":
      return pickTime(state, action.time);
    case "clearTime":
      return {
        ...state,
        time: null,
        barberId: state.mode === "specific_barber" ? state.barberId : null,
      };
    default:
      return withRange(state, nextRange(state, action));
  }
}

function slotSteps(state: BookingState, head: StepId[]): StepId[] {
  if (state.serviceId === null) return head;
  if (state.date === null) return [...head, "day"];
  return [...head, "day", "time"];
}

export function visibleSteps(state: BookingState): StepId[] {
  switch (state.mode) {
    case "specific_barber":
      return state.barberId === null ? ["barber"] : slotSteps(state, ["barber", "service"]);
    case "any_barber_at_time": {
      const steps = slotSteps(state, ["service"]);
      return state.time ? [...steps, "who"] : steps;
    }
    case "any_slot_in_range":
      return state.serviceId === null ? ["service"] : ["service", "range", "list"];
  }
}

export function toNewBooking(state: BookingState, comment: string): NewBooking | null {
  if (state.serviceId === null || state.time === null) return null;
  return {
    service_id: state.serviceId,
    barber_id: state.barberId,
    start: state.time.start,
    comment: comment.trim(),
  };
}
