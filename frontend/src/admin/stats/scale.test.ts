import {
  bands,
  barPath,
  columnPath,
  deltaPercent,
  labelStride,
  niceStep,
  niceTicks,
  scaleLinear,
  tickLabel,
} from "./scale";

describe("ticks", () => {
  it("picks round steps", () => {
    expect(niceStep(70_000, 4)).toBe(20_000);
    expect(niceStep(9, 4)).toBe(2.5);
    expect(niceStep(0, 4)).toBe(1);
    expect(niceStep(95, 4)).toBe(25);
  });

  it("covers the maximum from zero", () => {
    expect(niceTicks(70_000)).toEqual([0, 20_000, 40_000, 60_000, 80_000]);
    expect(niceTicks(0)).toEqual([0, 1]);
  });

  it("formats tick labels in full or compact", () => {
    expect(tickLabel(5000, 8000).replace(/\s/g, " ")).toBe("5 000");
    expect(tickLabel(20_000, 80_000)).toMatch(/^20\s?тыс\.$/);
  });
});

describe("scales and bands", () => {
  it("maps values linearly and clamps negatives", () => {
    const y = scaleLinear(100, 200);
    expect(y(50)).toBe(100);
    expect(y(-5)).toBe(0);
    expect(scaleLinear(0, 200)(10)).toBe(0);
  });

  it("keeps bars thin and centred", () => {
    const wide = bands(4, 400);
    expect(wide.bar).toBe(24);
    expect(wide.x(1)).toBe(138);
    const dense = bands(90, 450);
    expect(dense.bar).toBe(3);
    expect(bands(0, 100).band).toBe(100);
  });

  it("thins out labels", () => {
    expect(labelStride(90, 10)).toBe(9);
    expect(labelStride(5, 10)).toBe(1);
  });
});

describe("paths", () => {
  it("rounds only the data end of a column", () => {
    expect(columnPath(0, 10, 20, 90)).toBe("M0,100 V14 Q0,10 4,10 H16 Q20,10 20,14 V100 Z");
    expect(columnPath(0, 10, 20, 0)).toBe("");
  });

  it("rounds only the data end of a bar", () => {
    expect(barPath(10, 0, 50, 16)).toBe("M10,0 H56 Q60,0 60,4 V12 Q60,16 56,16 H10 Z");
    expect(barPath(10, 0, 0, 16)).toBe("");
  });
});

describe("deltaPercent", () => {
  it("compares with the previous period", () => {
    expect(deltaPercent(120, 100)).toBe(20);
    expect(deltaPercent(80, 100)).toBe(-20);
    expect(deltaPercent(80, 0)).toBeNull();
  });
});
