import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import type { NewBooking } from "../api/types";
import { server } from "../test/server";
import { client, makeBooking, priceText } from "../test/site/fixtures";
import { renderSite } from "../test/site/render";

function summary() {
  return within(screen.getByRole("complementary", { name: "Ваша запись" }));
}

async function pickSlot(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: /Мужская стрижка/ }));
  await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
  await user.click(await screen.findByRole("button", { name: "11:00" }));
}

describe("booking with a chosen barber", () => {
  it("books directly when the client is signed in", async () => {
    const user = userEvent.setup();
    let sent: NewBooking | null = null;
    renderSite("/");
    server.use(
      http.get("/api/me", () => HttpResponse.json(client)),
      http.post("/api/bookings", async ({ request }) => {
        sent = (await request.json()) as NewBooking;
        return HttpResponse.json(makeBooking(), { status: 201 });
      }),
    );

    await user.click(await screen.findByRole("button", { name: /Артём/ }));
    expect(screen.getByRole("heading", { name: "Выберите услугу" })).toHaveFocus();
    expect(await screen.findByText(priceText(2600))).toBeInTheDocument();
    await pickSlot(user);
    expect(screen.getByRole("button", { name: "11:00" })).toHaveAttribute("aria-pressed", "true");
    expect(summary().getByText("пт, 11 дек · 11:00")).toBeInTheDocument();
    expect(summary().getByText("1 ч")).toBeInTheDocument();
    expect(summary().getByText(/не позже чем за 2 ч/)).toBeInTheDocument();

    await user.click(summary().getByRole("button", { name: "Записаться" }));

    const title = await screen.findByRole("heading", { name: "пт, 11 дек, 11:00" });
    await waitFor(() => {
      expect(title).toHaveFocus();
    });
    expect(sent).toEqual({ service_id: 10, barber_id: 1, start: makeBooking().start, comment: "" });
    expect(screen.getByText("ул. Покровка, 12, м. Китай-город")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Добавить в календарь" })).toHaveAttribute(
      "href",
      "/api/me/bookings/501/ics",
    );
    expect(
      within(screen.getByRole("main")).getByRole("link", { name: "Мои записи" }),
    ).toHaveAttribute("href", "/my");

    await user.click(screen.getByRole("button", { name: "Записаться ещё раз" }));
    expect(await screen.findByRole("heading", { name: "Записаться" })).toBeInTheDocument();
  });

  it("refreshes the slots when someone books the time first", async () => {
    const user = userEvent.setup();
    let slotRequests = 0;
    renderSite("/");
    server.use(
      http.get("/api/me", () => HttpResponse.json(client)),
      http.get("/api/availability/slots", () => {
        slotRequests += 1;
        return HttpResponse.json([
          {
            start: "2026-12-11T11:00:00+03:00",
            end: "2026-12-11T12:00:00+03:00",
            barber_ids: [1],
          },
        ]);
      }),
      http.post("/api/bookings", () =>
        HttpResponse.json({ code: "slot_taken", message: "Занято" }, { status: 409 }),
      ),
    );

    await user.click(await screen.findByRole("button", { name: /Артём/ }));
    await pickSlot(user);
    await user.click(summary().getByRole("button", { name: "Записаться" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Это время только что заняли");
    expect(summary().getByText("не выбрано")).toBeInTheDocument();
    expect(summary().getByRole("button", { name: "Записаться" })).toBeDisabled();
    await waitFor(() => {
      expect(slotRequests).toBe(2);
    });
  });
});

describe("barber links and load errors", () => {
  it("opens a barber's deep link with the barber preselected", async () => {
    renderSite("/barber/oleg");
    expect(await screen.findByRole("button", { name: /Олег Петров/ })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(await screen.findAllByText(priceText(3200))).not.toHaveLength(0);
    expect(summary().getByText("Олег Петров")).toBeInTheDocument();
  });

  it("explains an unknown barber link", async () => {
    renderSite("/barber/nobody");
    expect(await screen.findByRole("heading", { name: "Такого мастера нет" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ко всем мастерам" })).toHaveAttribute("href", "/");
  });

  it("shows an error with a retry when barbers fail to load", async () => {
    const user = userEvent.setup();
    renderSite("/");
    server.use(
      http.get("/api/barbers", () =>
        HttpResponse.json({ code: "boom", message: "Сервер устал" }, { status: 500 }),
      ),
    );
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Сервер устал");
    server.use(http.get("/api/barbers", () => HttpResponse.json([])));
    await user.click(within(alert).getByRole("button", { name: "Повторить" }));
    expect(
      await screen.findByText("Сейчас нет мастеров, к которым можно записаться."),
    ).toBeInTheDocument();
  });
});
