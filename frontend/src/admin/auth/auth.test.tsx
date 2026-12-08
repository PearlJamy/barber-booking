import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";

import { USERS } from "../../test/admin/db";
import { renderAdmin } from "../../test/admin/render";

describe("staff authentication", () => {
  it("sends unauthenticated visitors to the login page", async () => {
    const { router } = renderAdmin("/admin/stats", { role: null });
    expect(await screen.findByRole("heading", { name: "Вход для персонала" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/admin/login");
  });

  it("lists demo accounts and signs in with one click", async () => {
    const { user, router } = renderAdmin("/admin/login", { role: null });
    const demo = await screen.findByRole("region", { name: "Демо-доступы" });
    expect(await within(demo).findByText("owner / owner-demo")).toBeInTheDocument();
    await user.click(within(demo).getByRole("button", { name: "Войти как Ольга" }));
    expect(await screen.findByRole("heading", { name: "Журнал" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/admin");
    const sidebar = screen.getByRole("banner", { name: "Админка" });
    expect(within(sidebar).getByText("Ольга")).toBeInTheDocument();
    expect(within(sidebar).getByText("Владелец")).toBeInTheDocument();
  });

  it("shows the server message for wrong credentials", async () => {
    const { user } = renderAdmin("/admin/login", { role: null });
    await user.type(await screen.findByLabelText("Логин"), "owner");
    await user.type(screen.getByLabelText("Пароль"), "nope");
    await user.click(screen.getByRole("button", { name: "Войти" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Неверный логин или пароль");
  });

  it("signs in with the form and signs out from the sidebar", async () => {
    const { user } = renderAdmin("/admin/login", { role: null });
    await user.type(await screen.findByLabelText("Логин"), "admin");
    await user.type(screen.getByLabelText("Пароль"), "admin-demo");
    await user.click(screen.getByRole("button", { name: "Войти" }));
    expect(await screen.findByText("Администратор")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Выйти" }));
    expect(await screen.findByRole("heading", { name: "Вход для персонала" })).toBeInTheDocument();
  });

  it("skips the form when already signed in", async () => {
    renderAdmin("/admin/login", { role: "owner" });
    expect(await screen.findByRole("heading", { name: "Журнал" })).toBeInTheDocument();
  });

  it("explains when demo mode is off", async () => {
    renderAdmin("/admin/login", {
      role: null,
      overrides: [http.get("/api/admin/auth/demo-accounts", () => HttpResponse.json([]))],
    });
    expect(await screen.findByText(/Демо-режим выключен/)).toBeInTheDocument();
  });

  it("offers a retry when the session check fails", async () => {
    let calls = 0;
    const { user } = renderAdmin("/admin", {
      role: "owner",
      overrides: [
        http.get("/api/admin/auth/me", () => {
          calls += 1;
          return calls === 1
            ? HttpResponse.json({ code: "down", message: "Сервер недоступен" }, { status: 503 })
            : HttpResponse.json(USERS.owner);
        }),
      ],
    });
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Сервер недоступен");
    await user.click(within(alert).getByRole("button", { name: "Повторить" }));
    expect(await screen.findByRole("heading", { name: "Журнал" })).toBeInTheDocument();
  });

  it("returns to the login page when the session expires", async () => {
    const { db } = renderAdmin("/admin/stats", {
      role: "owner",
      overrides: [
        http.get("/api/admin/stats", () => {
          db.user = null;
          return HttpResponse.json(
            { code: "not_authenticated", message: "Войдите заново" },
            { status: 401 },
          );
        }),
      ],
    });
    expect(await screen.findByRole("heading", { name: "Вход для персонала" })).toBeInTheDocument();
  });
});
