import { barbers, haircut } from "../../test/site/fixtures";
import { groupByDay } from "./nearest";
import { initialState } from "./state";
import { barberLabel, priceBarberId, servicePrice, totalLabel } from "./summary";

describe("summary labels", () => {
  const state = initialState("2026-12-10");

  it("names the barber or explains who will be assigned", () => {
    expect(barberLabel({ ...state, barberId: 1 }, barbers)).toBe("Артём");
    expect(barberLabel({ ...state, mode: "any_barber_at_time" }, barbers)).toBe("любой свободный");
    expect(barberLabel(state, barbers)).toBe("не выбран");
  });

  it("shows a price range until the price is exact", () => {
    expect(totalLabel(state, undefined)).toBeNull();
    expect(totalLabel(state, haircut)).toBe("2 000–3 200 ₽");
    expect(servicePrice({ ...haircut, price_to: 2000, price: null })).toBe("2 000 ₽");
    expect(totalLabel(state, { ...haircut, price: 2600 })).toBe("2 600 ₽");
    const picked = { start: "", end: "", barberIds: [2], price: 3200 };
    expect(totalLabel({ ...state, time: picked }, haircut)).toBe("3 200 ₽");
  });

  it("uses exact prices only for a chosen barber outside the nearest-window mode", () => {
    expect(priceBarberId({ ...state, barberId: 1 })).toBe(1);
    expect(priceBarberId({ ...state, mode: "any_slot_in_range", barberId: 1 })).toBeNull();
  });
});

describe("groupByDay", () => {
  it("groups slots by their Moscow date", () => {
    const slot = (start: string) => ({
      start,
      end: start,
      barber: { id: 1, name: "Артём", level: "middle" as const },
      price: 1,
    });
    const groups = groupByDay([
      slot("2026-12-10T20:30:00Z"),
      slot("2026-12-11T08:00:00+03:00"),
      slot("2026-12-11T09:00:00+03:00"),
    ]);
    expect(groups.map(([day, list]) => [day, list.length])).toEqual([
      ["2026-12-10", 1],
      ["2026-12-11", 2],
    ]);
  });
});
