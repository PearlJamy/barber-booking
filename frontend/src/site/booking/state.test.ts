import {
  type BookingState,
  bookingReducer,
  initialState,
  type PickedTime,
  toNewBooking,
  visibleSteps,
} from "./state";

const TODAY = "2026-12-10";
const time: PickedTime = {
  start: "2026-12-11T11:00:00+03:00",
  end: "2026-12-11T12:00:00+03:00",
  barberIds: [1, 2],
  price: null,
};

function run(state: BookingState, ...actions: Parameters<typeof bookingReducer>[1][]) {
  return actions.reduce(bookingReducer, state);
}

describe("booking reducer: specific barber", () => {
  const start = initialState(TODAY);

  it("walks barber, service, day and time", () => {
    const state = run(
      start,
      { type: "barber", barberId: 1 },
      { type: "service", serviceId: 10 },
      { type: "day", date: "2026-12-11" },
      { type: "time", time },
    );
    expect(state).toMatchObject({ barberId: 1, serviceId: 10, date: "2026-12-11", time });
    expect(visibleSteps(state)).toEqual(["barber", "service", "day", "time"]);
    expect(toNewBooking(state, "  к окну ")).toEqual({
      service_id: 10,
      barber_id: 1,
      start: time.start,
      comment: "к окну",
    });
  });

  it("starts with a preselected barber from a deep link", () => {
    const state = initialState(TODAY, 2);
    expect(state.barberId).toBe(2);
    expect(visibleSteps(state)).toEqual(["barber", "service"]);
  });

  it("clears the day and time when the barber changes but keeps the service", () => {
    const picked = run(
      start,
      { type: "barber", barberId: 1 },
      { type: "service", serviceId: 10 },
      { type: "day", date: "2026-12-11" },
      { type: "time", time },
      { type: "barber", barberId: 2 },
    );
    expect(picked).toMatchObject({ barberId: 2, serviceId: 10, date: null, time: null });
  });

  it("drops the time but keeps the barber after a conflict", () => {
    const state = run(
      start,
      { type: "barber", barberId: 1 },
      { type: "service", serviceId: 10 },
      { type: "day", date: "2026-12-11" },
      { type: "time", time },
      { type: "clearTime" },
    );
    expect(state).toMatchObject({ barberId: 1, date: "2026-12-11", time: null });
    expect(toNewBooking(state, "")).toBeNull();
  });
});

describe("booking reducer: any barber", () => {
  const start = run(
    initialState(TODAY),
    { type: "service", serviceId: 10 },
    {
      type: "mode",
      mode: "any_barber_at_time",
    },
  );

  it("keeps the service across modes and resets the rest", () => {
    expect(start).toMatchObject({ mode: "any_barber_at_time", serviceId: 10, barberId: null });
    expect(visibleSteps(start)).toEqual(["service", "day"]);
    expect(bookingReducer(start, { type: "mode", mode: "any_barber_at_time" })).toBe(start);
  });

  it("lets the client prefer one of the free barbers after picking a time", () => {
    const picked = run(start, { type: "day", date: "2026-12-11" }, { type: "time", time });
    expect(picked.barberId).toBeNull();
    expect(visibleSteps(picked)).toEqual(["service", "day", "time", "who"]);
    const preferred = bookingReducer(picked, { type: "barber", barberId: 2 });
    expect(preferred).toMatchObject({ barberId: 2, time });
    expect(bookingReducer(preferred, { type: "barber", barberId: 9 })).toBe(preferred);
    expect(bookingReducer(preferred, { type: "barber", barberId: null }).barberId).toBeNull();
  });

  it("forgets the preferred barber when the time is lost", () => {
    const state = run(
      start,
      { type: "day", date: "2026-12-11" },
      { type: "time", time },
      { type: "barber", barberId: 2 },
      { type: "clearTime" },
    );
    expect(state).toMatchObject({ barberId: null, time: null });
  });
});

describe("booking reducer: nearest window", () => {
  const start = bookingReducer(initialState(TODAY), { type: "mode", mode: "any_slot_in_range" });

  it("shows the range and the list once a service is chosen", () => {
    expect(visibleSteps(start)).toEqual(["service"]);
    const state = bookingReducer(start, { type: "service", serviceId: 11 });
    expect(visibleSteps(state)).toEqual(["service", "range", "list"]);
  });

  it("takes the barber and price from the picked slot", () => {
    const state = run(
      start,
      { type: "service", serviceId: 11 },
      { type: "time", time: { ...time, barberIds: [2], price: 3200 } },
    );
    expect(state.barberId).toBe(2);
    expect(toNewBooking(state, "")?.barber_id).toBe(2);
  });

  it("updates the range and clears a picked slot", () => {
    const picked = run(
      start,
      { type: "service", serviceId: 11 },
      { type: "time", time: { ...time, barberIds: [2], price: 3200 } },
    );
    const tomorrow = bookingReducer(picked, { type: "preset", preset: "tomorrow" });
    expect(tomorrow.range).toMatchObject({ preset: "tomorrow", from: "2026-12-11" });
    expect(tomorrow).toMatchObject({ time: null, barberId: null });
    const evening = bookingReducer(tomorrow, { type: "part", part: "evening" });
    expect(evening.range.part).toBe("evening");
    const custom = bookingReducer(evening, {
      type: "customRange",
      from: "2026-12-12",
      to: "2026-12-13",
    });
    expect(custom.range).toMatchObject({ preset: "custom", from: "2026-12-12", to: "2026-12-13" });
    expect(bookingReducer(custom, { type: "widen" }).range.to).toBe("2026-12-14");
  });
});
