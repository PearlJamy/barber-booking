import { screen, within } from "@testing-library/react";

import { renderAdmin } from "../../test/admin/render";

describe("barber schedule", () => {
  it("edits the weekly template", async () => {
    const { user, db } = renderAdmin("/admin/barbers/1");
    expect(await screen.findByRole("heading", { name: "Расписание: Артём" })).toBeInTheDocument();
    const saturday = screen
      .getByRole("rowheader", { name: "Суббота" })
      .closest("tr") as HTMLElement;
    expect(within(saturday).getByText("выходной")).toBeInTheDocument();
    await user.click(within(saturday).getByRole("checkbox"));
    const end = screen.getByLabelText("Суббота: конец");
    await user.clear(end);
    await user.type(end, "18:00");
    await user.click(screen.getByRole("button", { name: "Сохранить неделю" }));
    expect(await screen.findByText("Шаблон сохранён.")).toBeInTheDocument();
    expect(db.schedule.weekly).toContainEqual({ weekday: 5, start: "10:00", end: "18:00" });
    expect(db.schedule.weekly).toHaveLength(6);
  });

  it("refuses a shift that ends before it starts", async () => {
    const { user } = renderAdmin("/admin/barbers/1");
    const end = await screen.findByLabelText("Понедельник: конец");
    await user.clear(end);
    await user.type(end, "09:00");
    expect(screen.getByText("Конец смены должен быть позже начала.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Сохранить неделю" })).toBeDisabled();
  });

  it("adds a break and removes the vacation", async () => {
    const { user, db } = renderAdmin("/admin/barbers/1");
    const form = await screen.findByRole("form", { name: "Новое исключение" });
    await user.selectOptions(within(form).getByLabelText("Тип"), "Перерыв");
    await user.clear(within(form).getByLabelText("С"));
    await user.type(within(form).getByLabelText("С"), "2026-12-15");
    await user.clear(within(form).getByLabelText("По"));
    await user.type(within(form).getByLabelText("По"), "2026-12-15");
    await user.type(within(form).getByLabelText("Заметка"), "Врач");
    await user.click(within(form).getByRole("button", { name: "Добавить" }));
    expect(await screen.findByRole("rowheader", { name: "Перерыв" })).toBeInTheDocument();
    expect(db.schedule.exceptions.at(-1)).toMatchObject({
      kind: "break",
      date_from: "2026-12-15",
      start_time: "13:00",
      end_time: "14:00",
      note: "Врач",
    });
    await user.click(screen.getByRole("button", { name: /Удалить: Отпуск/ }));
    expect(await screen.findByRole("rowheader", { name: "Перерыв" })).toBeInTheDocument();
    expect(screen.queryByRole("rowheader", { name: "Отпуск" })).not.toBeInTheDocument();
  });

  it("validates exception dates", async () => {
    const { user } = renderAdmin("/admin/barbers/1");
    const form = await screen.findByRole("form", { name: "Новое исключение" });
    await user.clear(within(form).getByLabelText("По"));
    await user.type(within(form).getByLabelText("По"), "2020-01-01");
    await user.click(within(form).getByRole("button", { name: "Добавить" }));
    expect(within(form).getByRole("alert")).toHaveTextContent("Дата окончания раньше даты начала.");
  });

  it("shows the empty exceptions list", async () => {
    renderAdmin("/admin/barbers/1", {
      setup: (db) => {
        db.schedule = { ...db.schedule, exceptions: [] };
      },
    });
    expect(await screen.findByText(/Исключений нет/)).toBeInTheDocument();
  });

  it("rejects an unknown barber id", async () => {
    renderAdmin("/admin/barbers/abc");
    expect(await screen.findByText("Такого мастера нет.")).toBeInTheDocument();
  });
});
