import type { Pricing } from "../../api/types";
import { can } from "./permissions";
import { formatRub, levelPrice, priceFor } from "./pricing";
import { formatLongDay, hhmm, minuteOfDay, minutesFromHHMM, shopInstant } from "./time";

describe("time helpers", () => {
  it("reads minutes of the shop day", () => {
    expect(minutesFromHHMM("10:30")).toBe(630);
    expect(minutesFromHHMM("oops")).toBeNaN();
    expect(minuteOfDay("2026-12-10T08:15:00Z")).toBe(11 * 60 + 15);
    expect(minuteOfDay("09:45")).toBe(585);
  });

  it("formats and builds shop times", () => {
    expect(hhmm(605)).toBe("10:05");
    expect(shopInstant("2026-12-10", "16:00")).toBe("2026-12-10T16:00:00+03:00");
    expect(formatLongDay("2026-12-10")).toBe("четверг, 10 декабря");
  });
});

describe("pricing helpers", () => {
  const pricing: Pricing = {
    levels: [],
    services: [
      {
        id: 1,
        slug: "cut",
        name: "Стрижка",
        description: "",
        duration_min: 45,
        base_price: 2000,
        active: true,
        prices: { junior: 2000, middle: 2600, top: 3200 },
      },
    ],
    overrides: [{ barber_id: 2, service_id: 1, price: 3500 }],
  };

  it("prefers a personal price over the level price", () => {
    expect(priceFor(pricing, { id: 2, name: "И", level: "top" }, 1)).toBe(3500);
    expect(priceFor(pricing, { id: 1, name: "А", level: "middle" }, 1)).toBe(2600);
    expect(priceFor(pricing, { id: 1, name: "А", level: "middle" }, 9)).toBeNull();
  });

  it("rounds level prices to 50 roubles", () => {
    expect(levelPrice(1500, 1.3)).toBe(1950);
    expect(levelPrice(1700, 1.3)).toBe(2200);
  });

  it("groups thousands with a narrow space", () => {
    expect(formatRub(87_500)).toBe("87 500");
    expect(formatRub(900)).toBe("900");
  });
});

describe("permissions", () => {
  it("gives the owner every edit and the barber only the journal", () => {
    expect(can("owner", "pricing.edit")).toBe(true);
    expect(can("admin", "pricing.edit")).toBe(false);
    expect(can("admin", "schedule.edit")).toBe(true);
    expect(can("barber", "journal.view")).toBe(true);
    expect(can("barber", "booking.cancel")).toBe(false);
  });
});
