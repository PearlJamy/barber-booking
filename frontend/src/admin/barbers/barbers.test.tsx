import { screen, waitFor, within } from "@testing-library/react";

import { renderAdmin } from "../../test/admin/render";

describe("barbers", () => {
  it("lists barbers with level and status", async () => {
    renderAdmin("/admin/barbers");
    const row = (await screen.findByRole("rowheader", { name: "Денис" })).closest("tr");
    expect(row).not.toBeNull();
    expect(within(row as HTMLElement).getByText("мастер")).toBeInTheDocument();
    expect(within(row as HTMLElement).getByText("скрыт с сайта")).toBeInTheDocument();
    expect(within(row as HTMLElement).getByRole("link", { name: "Расписание" })).toHaveAttribute(
      "href",
      "/admin/barbers/3",
    );
  });

  it("adds a barber", async () => {
    const { user, db } = renderAdmin("/admin/barbers");
    await user.click(await screen.findByRole("button", { name: "Добавить мастера" }));
    const panel = screen.getByRole("dialog", { name: "Новый мастер" });
    await user.type(within(panel).getByLabelText("Имя"), "Глеб");
    await user.type(within(panel).getByLabelText("Адрес страницы (латиницей)"), "gleb");
    await user.selectOptions(within(panel).getByLabelText("Уровень"), "старший мастер");
    await user.type(within(panel).getByLabelText("О мастере"), "Фейды");
    await user.click(within(panel).getByRole("button", { name: "Добавить" }));
    expect(await screen.findByRole("rowheader", { name: "Глеб" })).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(db.barbers.at(-1)).toMatchObject({
      name: "Глеб",
      slug: "gleb",
      level: "middle",
      bio: "Фейды",
    });
  });

  it("edits a barber and hides him from the site", async () => {
    const { user, db } = renderAdmin("/admin/barbers");
    await user.click(await screen.findByRole("button", { name: "Изменить: Артём" }));
    const panel = screen.getByRole("dialog", { name: "Артём" });
    await user.click(within(panel).getByLabelText(/Показывать на сайте/));
    await user.click(within(panel).getByRole("button", { name: "Сохранить" }));
    await waitFor(() => {
      expect(screen.getAllByText("скрыт с сайта")).toHaveLength(2);
    });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(db.barbers[0]).toMatchObject({ name: "Артём", active: false });
  });

  it("shows the empty list", async () => {
    renderAdmin("/admin/barbers", {
      setup: (db) => {
        db.barbers = [];
      },
    });
    expect(await screen.findByText("Мастера ещё не добавлены.")).toBeInTheDocument();
  });
});
