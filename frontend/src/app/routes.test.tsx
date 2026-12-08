import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router";

import { routes } from "./routes";

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(<RouterProvider router={router} />);
}

describe("routing", () => {
  it("opens the booking site at the root", async () => {
    renderAt("/");
    expect(await screen.findByRole("heading", { name: "Записаться" })).toBeInTheDocument();
  });

  it("switches booking mode", async () => {
    renderAt("/");
    const anyBarber = await screen.findByRole("button", { name: "Любой мастер" });
    await userEvent.click(anyBarber);
    expect(anyBarber).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "К своему мастеру" })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });

  it.each([
    ["/admin", "Журнал"],
    ["/admin/barbers", "Мастера"],
    ["/admin/services", "Услуги и цены"],
    ["/admin/stats", "Статистика"],
  ])("opens admin section %s", async (path, title) => {
    renderAt(path);
    expect(await screen.findByRole("heading", { name: title })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: title })).toHaveAttribute("aria-current", "page");
  });

  it("shows not found for unknown paths", async () => {
    renderAt("/nope");
    expect(await screen.findByRole("heading", { name: "Такой страницы нет" })).toBeInTheDocument();
  });
});
