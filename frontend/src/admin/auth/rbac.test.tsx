import { screen, within } from "@testing-library/react";

import { renderAdmin } from "../../test/admin/render";

const navLinks = async () => {
  const nav = await screen.findByRole("navigation", { name: "Разделы" });
  return within(nav)
    .getAllByRole("link")
    .map((link) => link.textContent);
};

describe("role-based navigation", () => {
  it("shows every section to the owner", async () => {
    renderAdmin("/admin", { role: "owner" });
    expect(await navLinks()).toEqual(["Журнал", "Мастера", "Услуги и цены", "Статистика"]);
  });

  it("shows only the journal to a barber", async () => {
    renderAdmin("/admin", { role: "barber" });
    expect(await navLinks()).toEqual(["Журнал"]);
    expect(await screen.findByRole("heading", { name: "Журнал" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Новая запись" })).not.toBeInTheDocument();
  });

  it("blocks a barber from other sections", async () => {
    renderAdmin("/admin/stats", { role: "barber" });
    expect(await screen.findByRole("heading", { name: "Нет доступа" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Открыть журнал" })).toHaveAttribute("href", "/admin");
  });

  it("hides owner-only edits from the administrator", async () => {
    renderAdmin("/admin/services", { role: "admin" });
    expect(await screen.findByRole("heading", { name: "Услуги и цены" })).toBeInTheDocument();
    expect(await screen.findAllByText("2 000")).toHaveLength(2);
    expect(screen.queryByRole("button", { name: /изменить/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Сбросить/ })).not.toBeInTheDocument();
  });

  it("lets the administrator see barbers without editing them", async () => {
    renderAdmin("/admin/barbers", { role: "admin" });
    expect(await screen.findByRole("rowheader", { name: "Артём" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Добавить мастера" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Изменить/ })).not.toBeInTheDocument();
  });
});
