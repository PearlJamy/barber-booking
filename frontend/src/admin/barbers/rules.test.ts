import { exceptionError, formatDates, formatHours, normalizeException } from "./exceptions";
import { rowError, toRows, toWeekly } from "./weekly";

describe("weekly template", () => {
  it("round-trips shifts through editable rows", () => {
    const weekly = [
      { weekday: 0, start: "10:00", end: "20:00" },
      { weekday: 5, start: "11:00", end: "18:00" },
    ];
    const rows = toRows(weekly);
    expect(rows).toHaveLength(7);
    expect(rows[1]).toEqual({ on: false, start: "10:00", end: "20:00" });
    expect(toWeekly(rows)).toEqual(weekly);
  });

  it("validates a working day", () => {
    expect(rowError({ on: false, start: "", end: "" })).toBeNull();
    expect(rowError({ on: true, start: "", end: "20:00" })).toMatch(/Укажите/);
    expect(rowError({ on: true, start: "12:00", end: "11:00" })).toMatch(/позже/);
    expect(rowError({ on: true, start: "10:00", end: "11:00" })).toBeNull();
  });
});

describe("schedule exceptions", () => {
  const base = {
    kind: "break" as const,
    date_from: "2026-12-15",
    date_to: "2026-12-15",
    start_time: "13:00",
    end_time: "14:00",
    note: " врач ",
  };

  it("validates dates and times", () => {
    expect(exceptionError(base)).toBeNull();
    expect(exceptionError({ ...base, date_to: "" })).toBe("Укажите даты.");
    expect(exceptionError({ ...base, date_to: "2026-12-14" })).toMatch(/раньше/);
    expect(exceptionError({ ...base, end_time: null })).toBe("Укажите время.");
    expect(exceptionError({ ...base, end_time: "12:00" })).toMatch(/позже/);
    expect(exceptionError({ ...base, kind: "vacation", end_time: null })).toBeNull();
  });

  it("drops times for whole-day kinds", () => {
    expect(normalizeException({ ...base, kind: "day_off" })).toMatchObject({
      start_time: null,
      end_time: null,
      note: "врач",
    });
    expect(normalizeException(base)).toMatchObject({ start_time: "13:00", note: "врач" });
  });

  it("formats dates and hours", () => {
    expect(formatDates(base)).toBe("вт, 15 дек");
    expect(formatDates({ date_from: "2026-12-20", date_to: "2026-12-27" })).toBe(
      "вс, 20 дек – вс, 27 дек",
    );
    expect(formatHours(base)).toBe("13:00–14:00");
    expect(formatHours({ start_time: null, end_time: null })).toBe("весь день");
  });
});
