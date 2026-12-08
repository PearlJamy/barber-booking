import {
  averageUtilization,
  formatPercent,
  highlightDay,
  percent,
  presetRange,
  rangeLength,
} from "./summary";

const ref = { id: 1, name: "А", level: "junior" as const };

describe("stats summary", () => {
  it("weights utilization by working time", () => {
    expect(
      averageUtilization([
        { barber: ref, percent: 100, booked_min: 100, working_min: 100 },
        { barber: ref, percent: 0, booked_min: 0, working_min: 300 },
      ]),
    ).toBe(25);
    expect(averageUtilization([])).toBeNull();
  });

  it("formats percentages the Russian way", () => {
    expect(percent(0.085)).toBe("8,5 %");
    expect(formatPercent(72)).toBe("72 %");
  });

  it("builds preset ranges ending today", () => {
    expect(presetRange(7, "2026-12-10")).toEqual({
      date_from: "2026-12-04",
      date_to: "2026-12-10",
    });
    expect(rangeLength("2026-12-04", "2026-12-10")).toBe(7);
  });

  it("highlights today or the last day", () => {
    const days = [{ date: "2026-12-09" }, { date: "2026-12-10" }];
    expect(highlightDay(days, "2026-12-09")).toBe("2026-12-09");
    expect(highlightDay(days, "2026-12-20")).toBe("2026-12-10");
    expect(highlightDay([], "2026-12-20")).toBeNull();
  });
});
