import { DAY, NOW, TODAY } from "../../test/site/fixtures";
import { type BookingState, initialState } from "./state";
import { fromSearch, pruneUnknown, toSearch, type UrlContext } from "./url";

const ctx: UrlContext = { today: TODAY, now: NOW.getTime(), initialBarberId: null };
const START = `${DAY}T11:00:00+03:00`;
const END = `${DAY}T12:00:00+03:00`;
/** Query-string form: a raw "+" would turn into a space. */
const SLOT = `time=${encodeURIComponent(START)}&end=${encodeURIComponent(END)}`;

function parse(search: string, context: UrlContext = ctx) {
  return fromSearch(new URLSearchParams(search), context);
}

function state(patch: Partial<BookingState>): BookingState {
  return { ...initialState(TODAY), ...patch };
}

describe("booking URL", () => {
  it.each<[string, BookingState]>([
    ["barber, service and slot", state({ barberId: 1, serviceId: 10, date: DAY })],
    [
      "any barber with the chosen one",
      state({
        mode: "any_barber_at_time",
        serviceId: 10,
        date: DAY,
        barberId: 2,
        time: { start: START, end: END, barberIds: [1, 2], price: null },
      }),
    ],
    [
      "nearest window with a custom range",
      state({
        mode: "any_slot_in_range",
        serviceId: 11,
        barberId: 2,
        range: { preset: "custom", from: TODAY, to: DAY, part: "evening" },
        time: { start: START, end: END, barberIds: [2], price: 3200 },
      }),
    ],
  ])("round-trips %s", (_, original) => {
    const search = toSearch(original, "pick", null);
    expect(parse(search.toString()).state).toEqual(original);
  });

  it("keeps a fresh start out of the URL", () => {
    expect(toSearch(initialState(TODAY), "pick", null).toString()).toBe("");
    expect(toSearch(initialState(TODAY, 2), "pick", 2).toString()).toBe("");
  });

  it("restores a picked time and the confirm step", () => {
    const search = `barber=1&service=10&date=${DAY}&${SLOT}&step=confirm`;
    const parsed = parse(search);
    expect(parsed.stage).toBe("confirm");
    expect(parsed.state.time).toEqual({ start: START, end: END, barberIds: [1], price: null });
  });

  it.each([
    ["service without a barber", "service=10", state({})],
    ["a past day", "barber=1&service=10&date=2026-12-01", state({ barberId: 1, serviceId: 10 })],
    ["a garbage id", "barber=x1&service=10", state({})],
    ["an unknown mode", "mode=vip&barber=1", state({ barberId: 1 })],
    [
      "a time from another day",
      `barber=1&service=10&date=2026-12-12&${SLOT}`,
      state({ barberId: 1, serviceId: 10, date: "2026-12-12" }),
    ],
    [
      "a barber not free at that time",
      `mode=any&service=10&date=${DAY}&${SLOT}&free=1&barber=2`,
      state({
        mode: "any_barber_at_time",
        serviceId: 10,
        date: DAY,
        time: { start: START, end: END, barberIds: [1], price: null },
      }),
    ],
  ])("falls back to the nearest valid step on %s", (_, search, expected) => {
    expect(parse(search).state).toEqual(expected);
  });

  it("drops a slot that has already started and the confirm step with it", () => {
    const later = { ...ctx, now: Date.parse(START) + 1 };
    const parsed = parse(`barber=1&service=10&date=${DAY}&${SLOT}&step=confirm`, later);
    expect(parsed.state.time).toBeNull();
    expect(parsed.stage).toBe("pick");
  });

  it("takes the barber from the page path when the URL has none", () => {
    expect(parse("service=10", { ...ctx, initialBarberId: 2 }).state).toEqual(
      state({ barberId: 2, serviceId: 10 }),
    );
  });

  it("forgets a barber or service the shop no longer offers", () => {
    const picked = state({ barberId: 9, serviceId: 10, date: DAY });
    expect(pruneUnknown(picked, [{ id: 1 }], [{ id: 10 }])).toEqual(state({}));
    const unknownService = state({ barberId: 1, serviceId: 99 });
    expect(pruneUnknown(unknownService, [{ id: 1 }], [{ id: 10 }])).toEqual(state({ barberId: 1 }));
    expect(pruneUnknown(picked, undefined, undefined)).toBe(picked);
  });
});
