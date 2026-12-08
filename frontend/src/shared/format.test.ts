import {
  addDays,
  dateKey,
  formatDateTime,
  formatDay,
  formatDuration,
  formatPhone,
  formatPrice,
  formatPriceRange,
  formatTime,
  normalizePhone,
} from "./format";

const N = "\u202f";

describe("format", () => {
  it.each([
    [800, `800${N}₽`],
    [2500, `2${N}500${N}₽`],
    [12000, `12${N}000${N}₽`],
  ])("price %d", (value, text) => {
    expect(formatPrice(value)).toBe(text);
  });

  it("price range", () => {
    expect(formatPriceRange(2500, 4000)).toBe(`2${N}500–4${N}000${N}₽`);
    expect(formatPriceRange(1800, 1800)).toBe(`1${N}800${N}₽`);
  });

  it.each([
    [45, "45 мин"],
    [60, "1 ч"],
    [75, "1 ч 15 мин"],
  ])("duration %d", (minutes, text) => {
    expect(formatDuration(minutes)).toBe(text);
  });

  it("formats in the shop time zone", () => {
    expect(formatTime("2026-12-13T08:30:00Z")).toBe("11:30");
    expect(dateKey("2026-12-12T22:30:00Z")).toBe("2026-12-13");
    expect(formatDay("2026-12-13")).toBe("вс, 13 дек");
    expect(formatDateTime("2026-12-13T08:30:00+00:00")).toBe("вс, 13 дек · 11:30");
  });

  it("adds days across months", () => {
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
  });

  it.each([
    ["+7 (999) 123-45-67", "+79991234567"],
    ["89991234567", "+79991234567"],
    ["9991234567", "+79991234567"],
    ["12345", null],
    ["+1 999 123 45 67", null],
  ])("normalizes phone %s", (input, phone) => {
    expect(normalizePhone(input)).toBe(phone);
  });

  it("formats phone", () => {
    expect(formatPhone("+79991234567")).toBe("+7 999 123-45-67");
    expect(formatPhone("123")).toBe("123");
  });
});
