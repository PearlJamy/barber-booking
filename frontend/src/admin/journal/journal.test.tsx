import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";

import { renderAdmin } from "../../test/admin/render";

const block = (name: RegExp) => screen.findByRole("button", { name });

describe("journal", () => {
  it("renders barbers as columns and bookings as blocks", async () => {
    renderAdmin("/admin?date=2026-12-10");
    expect(await screen.findByText("Илья")).toBeInTheDocument();
    expect(screen.getByText("четверг, 10 декабря")).toBeInTheDocument();
    expect(await block(/^11:00–11:45, Иван Петров, Мужская стрижка$/)).toBeInTheDocument();
    const cancelled = await block(/Пётр Смирнов.*отменено/);
    expect(cancelled).toHaveClass("jr-booking--cancelled");
    expect(within(cancelled).getByText("отменено")).toBeInTheDocument();
    expect(await block(/12:00–13:00.*пришёл/)).toBeInTheDocument();
    expect(await block(/15:00–15:30.*не пришёл/)).toBeInTheDocument();
    expect(screen.queryByTestId("now-line")).not.toBeInTheDocument();
  });

  it("opens booking details and marks the client as arrived", async () => {
    const { user } = renderAdmin("/admin?date=2026-12-10");
    await user.click(await block(/Иван Петров/));
    const panel = screen.getByRole("dialog", { name: "Запись" });
    expect(within(panel).getByRole("link", { name: "+7 916 111-22-33" })).toHaveAttribute(
      "href",
      "tel:+79161112233",
    );
    expect(within(panel).getByText("Покороче на висках")).toBeInTheDocument();
    expect(within(panel).getByText("Telegram")).toBeInTheDocument();
    expect(within(panel).getByText("2 500 ₽")).toBeInTheDocument();
    await user.click(within(panel).getByRole("button", { name: "Пришёл" }));
    expect(await block(/Иван Петров.*пришёл/)).toBeInTheDocument();
    expect(within(panel).queryByRole("button", { name: "Пришёл" })).not.toBeInTheDocument();
    expect(within(panel).getByText("пришёл")).toBeInTheDocument();
  });

  it("asks before cancelling a booking", async () => {
    const { user } = renderAdmin("/admin?date=2026-12-10");
    await user.click(await block(/Иван Петров/));
    await user.click(screen.getByRole("button", { name: "Отменить" }));
    await user.click(screen.getByRole("button", { name: "Не отменять" }));
    await user.click(screen.getByRole("button", { name: "Отменить" }));
    await user.click(screen.getByRole("button", { name: "Да, отменить" }));
    expect(await block(/Иван Петров.*отменено/)).toBeInTheDocument();
  });

  it("closes the panel with Escape", async () => {
    const { user } = renderAdmin("/admin?date=2026-12-10");
    await user.click(await block(/Иван Петров/));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("shows the server refusal for a status change", async () => {
    const { user } = renderAdmin("/admin?date=2026-12-10", {
      overrides: [
        http.post("/api/admin/bookings/:id/status", () =>
          HttpResponse.json({ code: "forbidden", message: "Недостаточно прав" }, { status: 403 }),
        ),
      ],
    });
    await user.click(await block(/Иван Петров/));
    await user.click(screen.getByRole("button", { name: "Не пришёл" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Недостаточно прав");
  });

  it("lets a barber mark own bookings but not cancel them", async () => {
    const { user } = renderAdmin("/admin?date=2026-12-10", { role: "barber" });
    await user.click(await block(/Иван Петров/));
    expect(screen.getByRole("button", { name: "Не пришёл" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Отменить" })).not.toBeInTheDocument();
    expect(screen.queryByText("Илья")).not.toBeInTheDocument();
  });
});

describe("journal navigation and states", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-01T12:30:00+03:00"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("moves between days", async () => {
    const { user, router } = renderAdmin("/admin?date=2026-12-10");
    await screen.findByText("четверг, 10 декабря");
    await user.click(screen.getByRole("button", { name: "Следующий день" }));
    expect(await screen.findByText("пятница, 11 декабря")).toBeInTheDocument();
    expect(router.state.location.search).toBe("?date=2026-12-11");
    await user.click(screen.getByRole("button", { name: "Предыдущий день" }));
    await user.click(screen.getByRole("button", { name: "Предыдущий день" }));
    expect(await screen.findByText("среда, 9 декабря")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Сегодня" }));
    expect(router.state.location.search).toBe("");
  });

  it("shows the empty day and the no-barber states", async () => {
    renderAdmin("/admin?date=2026-12-10", {
      setup: (db) => {
        db.bookings = [];
      },
    });
    expect(await screen.findByText("Записей на этот день нет.")).toBeInTheDocument();
  });

  it("explains a day without working barbers", async () => {
    renderAdmin("/admin?date=2026-12-10", {
      setup: (db) => {
        db.barbers = db.barbers.map((b) => ({ ...b, active: false }));
      },
    });
    expect(await screen.findByText(/никто из мастеров не работает/)).toBeInTheDocument();
  });

  it("offers a retry when the journal fails to load", async () => {
    let failed = false;
    const { user } = renderAdmin("/admin?date=2026-12-10", {
      overrides: [
        http.get("/api/admin/journal", () => {
          if (failed) return undefined;
          failed = true;
          return HttpResponse.error();
        }),
      ],
    });
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Нет связи с сервером");
    await user.click(within(alert).getByRole("button", { name: "Повторить" }));
    expect(await block(/Иван Петров/)).toBeInTheDocument();
  });
});

describe("journal on today", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-10T12:30:00+03:00"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("draws the current time line", async () => {
    renderAdmin("/admin");
    const line = await screen.findByTestId("now-line");
    expect(line).toHaveTextContent("12:30");
  });
});
