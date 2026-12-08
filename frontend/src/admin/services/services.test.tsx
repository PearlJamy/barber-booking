import { screen, within } from "@testing-library/react";

import { renderAdmin } from "../../test/admin/render";

const serviceRow = async (name: string) =>
  (await screen.findByRole("rowheader", { name })).closest("tr") as HTMLElement;

describe("services and prices", () => {
  it("shows the level matrix with durations", async () => {
    renderAdmin("/admin/services");
    const row = await serviceRow("Мужская стрижка");
    expect(
      within(row)
        .getAllByRole("cell")
        .map((c) => c.textContent.replace(/\s/g, " ")),
    ).toEqual(["45 мин", "2 000", "2 000", "2 600", "3 200"]);
    expect(screen.getByRole("columnheader", { name: "арт-директор, ₽" })).toBeInTheDocument();
  });

  it("lets the owner edit a base price inline", async () => {
    const { user, db } = renderAdmin("/admin/services");
    const row = await serviceRow("Борода");
    await user.click(within(row).getByRole("button", { name: /Базовая цена: Борода/ }));
    const input = within(row).getByRole("spinbutton", { name: "Базовая цена: Борода" });
    await user.clear(input);
    await user.type(input, "1800{Enter}");
    expect(
      await within(row).findByRole("button", { name: /1\s800, изменить/ }),
    ).toBeInTheDocument();
    expect(within(row).getByText("2 900")).toBeInTheDocument();
    expect(db.pricing.services[1]?.base_price).toBe(1800);
  });

  it("cancels an inline edit with Escape", async () => {
    const { user } = renderAdmin("/admin/services");
    const row = await serviceRow("Борода");
    await user.click(within(row).getByRole("button", { name: /Базовая цена: Борода/ }));
    await user.keyboard("{Escape}");
    expect(within(row).queryByRole("spinbutton")).not.toBeInTheDocument();
    await user.click(within(row).getByRole("button", { name: /Базовая цена: Борода/ }));
    await user.click(within(row).getByRole("button", { name: "Отмена" }));
    expect(within(row).queryByRole("spinbutton")).not.toBeInTheDocument();
  });

  it("updates a level multiplier", async () => {
    const { user } = renderAdmin("/admin/services");
    await user.click(await screen.findByRole("button", { name: /Коэффициент: арт-директор/ }));
    const input = screen.getByRole("spinbutton", { name: "Коэффициент: арт-директор" });
    await user.clear(input);
    await user.type(input, "2");
    await user.click(screen.getByRole("button", { name: "Сохранить" }));
    const row = await serviceRow("Мужская стрижка");
    expect(await within(row).findByText("4 000")).toBeInTheDocument();
  });

  it("sets and clears a personal price", async () => {
    const { user, db } = renderAdmin("/admin/services");
    const form = await screen.findByRole("form", { name: "Новая персональная цена" });
    await user.selectOptions(within(form).getByLabelText("Мастер"), "Артём");
    await user.selectOptions(within(form).getByLabelText("Услуга"), "Мужская стрижка");
    await user.type(within(form).getByLabelText("Цена, ₽"), "2700");
    await user.click(within(form).getByRole("button", { name: "Задать цену" }));
    expect(await screen.findByText("2 700")).toBeInTheDocument();
    expect(db.pricing.overrides).toContainEqual({ barber_id: 1, service_id: 1, price: 2700 });
    await user.click(screen.getByRole("button", { name: "Сбросить цену: Илья, Борода" }));
    await screen.findByRole("button", { name: "Сбросить цену: Артём, Мужская стрижка" });
    expect(screen.queryByRole("button", { name: /Илья, Борода/ })).not.toBeInTheDocument();
  });

  it("shows empty states", async () => {
    renderAdmin("/admin/services", {
      setup: (db) => {
        db.pricing = { ...db.pricing, services: [], overrides: [] };
      },
    });
    expect(await screen.findByText("Услуги ещё не добавлены.")).toBeInTheDocument();
    expect(await screen.findByText(/Персональных цен нет/)).toBeInTheDocument();
  });
});
