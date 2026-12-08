import { act, screen, waitFor } from "@testing-library/react";

import { renderAdmin } from "../test/admin/render";

describe("admin URLs", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-10T12:00:00+03:00"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("leads home to the journal from the brand", async () => {
    const { user, router } = renderAdmin("/admin/stats?days=7");
    await user.click(await screen.findByRole("link", { name: "БарберПлюс" }));
    expect(await screen.findByRole("heading", { name: "Журнал" })).toBeInTheDocument();
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/admin");
    });
  });

  it("keeps the stats period in the URL", async () => {
    const { user, router } = renderAdmin("/admin/stats?days=7");
    expect(await screen.findByText(/к предыдущим 7 дн\./)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "90 дней" }));
    expect(router.state.location.search).toBe("?days=90");
    await act(() => router.navigate(-1));
    expect(await screen.findByText(/к предыдущим 7 дн\./)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "7 дней" })).toHaveAttribute("aria-pressed", "true");
  });

  it("restores a custom stats period", async () => {
    renderAdmin("/admin/stats?from=2026-11-01&to=2026-12-10");
    expect(await screen.findByText(/к предыдущим 40 дн\./)).toBeInTheDocument();
    expect(screen.getByLabelText("С")).toHaveValue("2026-11-01");
  });

  it("keeps the journal panel in the URL", async () => {
    const { user, router } = renderAdmin("/admin?date=2026-12-10");
    await user.click(await screen.findByRole("button", { name: "Новая запись" }));
    expect(router.state.location.search).toBe("?date=2026-12-10&panel=new");
    expect(screen.getByRole("dialog", { name: "Новая запись" })).toBeInTheDocument();
    await act(() => router.navigate(-1));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("reopens the barber being edited after a reload", async () => {
    renderAdmin("/admin/barbers?edit=1");
    expect(await screen.findByRole("dialog", { name: "Артём" })).toBeInTheDocument();
  });
});
