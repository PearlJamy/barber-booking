import { screen, within } from "@testing-library/react";

import { seedStats } from "../../test/admin/db";
import { renderAdmin } from "../../test/admin/render";

describe("statistics", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-10T12:00:00+03:00"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("leads with revenue and its change", async () => {
    renderAdmin("/admin/stats");
    expect(await screen.findByText("120 000 ₽")).toHaveClass("hero__value");
    expect(screen.getByText(/\+20 % к предыдущим 30 дн\./)).toBeInTheDocument();
    expect(screen.getByText("50")).toBeInTheDocument();
    expect(screen.getByText("8 %")).toBeInTheDocument();
    expect(screen.getByText("12 / 30")).toBeInTheDocument();
    expect(screen.getByText("61 %")).toBeInTheDocument();
  });

  it("draws accessible charts with table views", async () => {
    renderAdmin("/admin/stats");
    expect(await screen.findByRole("img", { name: "Выручка по дням, ₽" })).toBeInTheDocument();
    const utilization = screen.getByRole("figure", { name: "Загрузка мастеров, %" });
    expect(within(utilization).getByRole("rowheader", { name: "Артём" })).toBeInTheDocument();
    expect(within(utilization).getAllByText("72 %").length).toBeGreaterThan(0);
    const channels = screen.getByRole("figure", { name: "Записи по каналам" });
    expect(within(channels).getAllByText("Telegram").length).toBeGreaterThan(0);
    const top = screen.getByRole("region", { name: "Популярные услуги" });
    expect(within(top).getByText("87 500")).toBeInTheDocument();
    const current = document.querySelector(".chart__bar--current");
    expect(current).not.toBeNull();
  });
});

describe("statistics period and states", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-10T12:00:00+03:00"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("switches the period", async () => {
    const { user } = renderAdmin("/admin/stats");
    await screen.findByText("120 000 ₽");
    await user.click(screen.getByRole("button", { name: "7 дней" }));
    expect(await screen.findByText(/к предыдущим 7 дн\./)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "7 дней" })).toHaveAttribute("aria-pressed", "true");
    const custom = screen.getByRole("form", { name: "Свой период" });
    await user.clear(within(custom).getByLabelText("С"));
    await user.type(within(custom).getByLabelText("С"), "2026-11-01");
    await user.click(within(custom).getByRole("button", { name: "Показать" }));
    expect(await screen.findByText(/к предыдущим 40 дн\./)).toBeInTheDocument();
  });

  it("offers a wider period when there is no data", async () => {
    const { user } = renderAdmin("/admin/stats", {
      setup: (db) => {
        db.stats = (from, to) => ({
          date_from: from,
          date_to: to,
          revenue: { total: 0, previous_total: 0, by_day: [] },
          bookings: { total: 0, completed: 0, cancelled: 0, no_show: 0 },
          no_show_rate: 0,
          utilization: [],
          channels: [],
          top_services: [],
          clients: { new: 0, returning: 0 },
        });
      },
    });
    expect(await screen.findByText("За этот период записей нет.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Показать 90 дней" }));
    expect(screen.getByRole("button", { name: "90 дней" })).toHaveAttribute("aria-pressed", "true");
  });

  it.each([
    [150_000, /^−20 % к предыдущим 30 дн\./, "hero__delta--down"],
    [0, /^В предыдущем периоде выручки не было\.$/, "hero__delta"],
  ])("describes the change against %i", async (previous, text, className) => {
    renderAdmin("/admin/stats", {
      setup: (db) => {
        db.stats = (from, to) => {
          const stats = seedStats(from, to);
          return { ...stats, revenue: { ...stats.revenue, previous_total: previous } };
        };
      },
    });
    expect(await screen.findByText(text)).toHaveClass(className);
  });

  it("shows an error with retry", async () => {
    renderAdmin("/admin/stats", {
      setup: (db) => {
        db.stats = null;
      },
    });
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Статистика недоступна");
    expect(within(alert).getByRole("button", { name: "Повторить" })).toBeInTheDocument();
  });
});
