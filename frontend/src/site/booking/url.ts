import { dateKey } from "../../shared/format";
import { customRange, type DateRange, type DayPart, defaultRange, presetDates } from "./range";
import { type BookingState, initialState, type Mode, type PickedTime } from "./state";

/** Where the client is in the booking: choosing, confirming the phone, or booked. */
export type Stage = "pick" | "confirm" | "done";

export interface BookingUrl {
  state: BookingState;
  stage: Stage;
}

/** What the parser needs besides the URL: the clock and a barber fixed by the page path. */
export interface UrlContext {
  today: string;
  now: number;
  initialBarberId: number | null;
}

const MODE_SLUG: Record<Mode, string> = {
  specific_barber: "barber",
  any_barber_at_time: "any",
  any_slot_in_range: "nearest",
};
const SLUG_MODE = new Map(Object.entries(MODE_SLUG).map(([mode, slug]) => [slug, mode as Mode]));
const PARTS = new Set<DayPart>(["any", "morning", "day", "evening"]);
const DATE = /^\d{4}-\d{2}-\d{2}$/;

function positiveInt(raw: string | null): number | null {
  if (raw === null || !/^\d+$/.test(raw)) return null;
  const value = Number(raw);
  return value > 0 && Number.isSafeInteger(value) ? value : null;
}

function idList(raw: string | null): number[] {
  if (!raw) return [];
  const ids = raw.split(",").map(positiveInt);
  return ids.every((id) => id !== null) ? ids : [];
}

function instant(raw: string | null): number | null {
  if (!raw) return null;
  const ms = Date.parse(raw);
  return Number.isNaN(ms) ? null : ms;
}

function futureDate(raw: string | null, today: string): string | null {
  return raw && DATE.test(raw) && raw >= today ? raw : null;
}

function parseRange(params: URLSearchParams, today: string): DateRange {
  const base = defaultRange(today);
  const rawPart = params.get("part") as DayPart | null;
  const part = rawPart && PARTS.has(rawPart) ? rawPart : base.part;
  const preset = params.get("preset");
  if (preset === "custom") {
    const from = futureDate(params.get("from"), today);
    const to = futureDate(params.get("to"), today);
    if (from && to) return { ...customRange(base, from, to), part };
  }
  if (preset === "tomorrow" || preset === "weekend") {
    return { ...base, preset, ...presetDates(preset, today), part };
  }
  return { ...base, part };
}

function slotBarbers(params: URLSearchParams, mode: Mode, barberId: number | null): number[] {
  if (mode === "any_barber_at_time") return idList(params.get("free"));
  const own = mode === "specific_barber" ? barberId : positiveInt(params.get("barber"));
  return own === null ? [] : [own];
}

/** Start and end of a slot that has not begun yet. */
function futureSlot(params: URLSearchParams, now: number): { start: string; end: string } | null {
  const start = params.get("time") ?? "";
  const end = params.get("end") ?? "";
  const startMs = instant(start);
  const endMs = instant(end);
  if (startMs === null || endMs === null || startMs <= now || endMs <= startMs) return null;
  return { start, end };
}

function parseTime(params: URLSearchParams, state: BookingState, now: number): PickedTime | null {
  const slot = futureSlot(params, now);
  if (slot === null) return null;
  const { start, end } = slot;
  if (state.mode !== "any_slot_in_range" && dateKey(start) !== state.date) return null;
  const barberIds = slotBarbers(params, state.mode, state.barberId);
  if (barberIds.length === 0) return null;
  const price = state.mode === "any_slot_in_range" ? positiveInt(params.get("price")) : null;
  return { start, end, barberIds, price };
}

function chosenBarber(params: URLSearchParams, state: BookingState): number | null {
  const { mode, time } = state;
  if (mode === "any_slot_in_range") return time?.barberIds[0] ?? null;
  if (mode === "specific_barber") return state.barberId;
  const barber = positiveInt(params.get("barber"));
  return barber !== null && time?.barberIds.includes(barber) ? barber : null;
}

/** Builds the state from the URL, dropping every value whose prerequisites are missing or stale. */
function parseState(params: URLSearchParams, ctx: UrlContext): BookingState {
  const mode = SLUG_MODE.get(params.get("mode") ?? "") ?? "specific_barber";
  const barberId =
    mode === "specific_barber" ? (positiveInt(params.get("barber")) ?? ctx.initialBarberId) : null;
  const state = { ...initialState(ctx.today, barberId), mode };
  if (mode === "specific_barber" && barberId === null) return state;
  const serviceId = positiveInt(params.get("service"));
  if (serviceId === null) return state;
  if (mode === "any_slot_in_range") {
    const withRange = { ...state, serviceId, range: parseRange(params, ctx.today) };
    const time = parseTime(params, withRange, ctx.now);
    return { ...withRange, time, barberId: chosenBarber(params, { ...withRange, time }) };
  }
  const date = futureDate(params.get("date"), ctx.today);
  if (date === null) return { ...state, serviceId };
  const withDate = { ...state, serviceId, date };
  const time = parseTime(params, withDate, ctx.now);
  return { ...withDate, time, barberId: chosenBarber(params, { ...withDate, time }) };
}

export function fromSearch(params: URLSearchParams, ctx: UrlContext): BookingUrl {
  const state = parseState(params, ctx);
  const step = params.get("step");
  if (step === "done") return { state, stage: "done" };
  const ready = state.serviceId !== null && state.time !== null;
  return { state, stage: step === "confirm" && ready ? "confirm" : "pick" };
}

function writeRange(params: URLSearchParams, range: DateRange): void {
  if (range.preset === "custom") {
    params.set("preset", "custom");
    params.set("from", range.from);
    params.set("to", range.to);
  } else if (range.preset !== "today") {
    params.set("preset", range.preset);
  }
  if (range.part !== "any") params.set("part", range.part);
}

function writeTime(params: URLSearchParams, state: BookingState, time: PickedTime): void {
  params.set("time", time.start);
  params.set("end", time.end);
  if (state.mode === "any_barber_at_time") params.set("free", time.barberIds.join(","));
  if (state.mode === "any_slot_in_range" && time.price !== null) {
    params.set("price", String(time.price));
  }
}

function writeBarber(params: URLSearchParams, state: BookingState, initial: number | null): void {
  const { mode, barberId } = state;
  if (barberId === null) return;
  if (mode === "specific_barber" && barberId === initial) return;
  params.set("barber", String(barberId));
}

/** The inverse of `fromSearch`: only what differs from a fresh start goes into the URL. */
export function toSearch(state: BookingState, stage: Stage, initialBarberId: number | null) {
  const params = new URLSearchParams();
  if (state.mode !== "specific_barber") params.set("mode", MODE_SLUG[state.mode]);
  writeBarber(params, state, initialBarberId);
  if (state.serviceId !== null) params.set("service", String(state.serviceId));
  if (state.mode === "any_slot_in_range") writeRange(params, state.range);
  else if (state.date !== null) params.set("date", state.date);
  if (state.time) writeTime(params, state, state.time);
  if (stage !== "pick") params.set("step", stage);
  return params;
}

interface WithId {
  id: number;
}

function known(list: readonly WithId[] | undefined, id: number | null): boolean {
  return id === null || list === undefined || list.some((item) => item.id === id);
}

/** Drops a barber or service the shop no longer offers once the catalogue has loaded. */
export function pruneUnknown(
  state: BookingState,
  barbers: readonly WithId[] | undefined,
  services: readonly WithId[] | undefined,
): BookingState {
  const fresh = { ...initialState(state.today), mode: state.mode, range: state.range };
  const ownBarber = state.mode === "specific_barber" ? state.barberId : null;
  if (!known(barbers, ownBarber)) return fresh;
  if (!known(services, state.serviceId)) return { ...fresh, barberId: ownBarber };
  return state;
}
