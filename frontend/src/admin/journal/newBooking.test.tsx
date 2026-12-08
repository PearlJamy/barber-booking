import { screen, within } from "@testing-library/react";

import { renderAdmin } from "../../test/admin/render";

describe("new booking", () => {
  it("creates a booking from the journal", async () => {
    const { user, db } = renderAdmin("/admin?date=2026-12-10");
    await user.click(await screen.findByRole("button", { name: "Новая запись" }));
    const panel = screen.getByRole("dialog", { name: "Новая запись" });
    await user.selectOptions(await within(panel).findByLabelText("Мастер"), "Илья");
    expect(within(panel).getByText("45 мин · 3 200 ₽")).toBeInTheDocument();
    await user.selectOptions(within(panel).getByLabelText("Услуга"), "Борода");
    expect(within(panel).getByText("30 мин · 2 900 ₽")).toBeInTheDocument();
    await user.clear(within(panel).getByLabelText("Время"));
    await user.type(within(panel).getByLabelText("Время"), "16:00");
    await user.type(within(panel).getByLabelText("Имя клиента"), "Сергей");
    await user.type(within(panel).getByLabelText("Телефон"), "8 916 555-44-33");
    await user.type(within(panel).getByLabelText("Комментарий"), "Первый раз");
    await user.click(within(panel).getByRole("button", { name: "Записать" }));
    expect(await screen.findByRole("dialog", { name: "Запись" })).toHaveTextContent("Сергей");
    expect(db.bookings?.at(-1)).toMatchObject({
      barber_id: 2,
      start: "2026-12-10T16:00:00+03:00",
      client: { name: "Сергей", phone: "+79165554433" },
      comment: "Первый раз",
    });
  });

  it("checks the phone before sending", async () => {
    const { user } = renderAdmin("/admin?date=2026-12-10");
    await user.click(await screen.findByRole("button", { name: "Новая запись" }));
    const panel = screen.getByRole("dialog", { name: "Новая запись" });
    await user.type(await within(panel).findByLabelText("Имя клиента"), "Сергей");
    await user.type(within(panel).getByLabelText("Телефон"), "123");
    await user.click(within(panel).getByRole("button", { name: "Записать" }));
    expect(within(panel).getByText(/Введите телефон полностью/)).toBeInTheDocument();
    expect(within(panel).getByLabelText("Телефон")).toHaveAttribute("aria-invalid", "true");
  });
});
