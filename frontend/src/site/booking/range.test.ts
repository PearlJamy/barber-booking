import { customRange, defaultRange, partHours, presetDates, widenRange } from "./range";

describe("date ranges", () => {
  it.each([
    ["today", "2026-12-10", "2026-12-10", "2026-12-10"],
    ["tomorrow", "2026-12-10", "2026-12-11", "2026-12-11"],
    ["weekend", "2026-12-10", "2026-12-12", "2026-12-13"],
    ["weekend", "2026-12-12", "2026-12-12", "2026-12-13"],
    ["weekend", "2026-12-13", "2026-12-13", "2026-12-13"],
  ] as const)("%s from %s is %s..%s", (preset, today, from, to) => {
    expect(presetDates(preset, today)).toEqual({ from, to });
  });

  it("starts from today at any time of day", () => {
    expect(defaultRange("2026-12-10")).toEqual({
      preset: "today",
      from: "2026-12-10",
      to: "2026-12-10",
      part: "any",
    });
  });

  it("never lets a custom range end before it starts", () => {
    const range = customRange(defaultRange("2026-12-10"), "2026-12-15", "2026-12-12");
    expect(range).toMatchObject({ preset: "custom", from: "2026-12-15", to: "2026-12-15" });
  });

  it("widens by one day across a month boundary", () => {
    const range = { ...defaultRange("2026-12-31"), to: "2026-12-31" };
    expect(widenRange(range)).toMatchObject({ preset: "custom", to: "2027-01-01" });
  });

  it("maps a time of day to query hours", () => {
    expect(partHours("morning")).toEqual({ time_from: "10:00", time_to: "13:00" });
    expect(partHours("any")).toEqual({});
  });
});
