import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import type { Booking } from "../../api/types";
import { server } from "../../test/server";
import { client, makeBooking } from "../../test/site/fixtures";
import { unauthorized } from "../../test/site/handlers";
import { renderSite } from "../../test/site/render";

const upcoming = makeBooking();
const locked = makeBooking({
  id: 502,
  start: "2026-12-10T10:00:00+03:00",
  end: "2026-12-10T11:00:00+03:00",
  changeable_until: "2026-12-10T08:00:00+03:00",
});
const past = makeBooking({
  id: 503,
  start: "2026-12-01T10:00:00+03:00",
  end: "2026-12-01T11:00:00+03:00",
  status: "completed",
});

function mockAccount(initial: Booking[]) {
  let bookings = initial;
  const replace = (next: Booking) => {
    bookings = bookings.map((b) => (b.id === next.id ? next : b));
    return HttpResponse.json(next);
  };
  const calls: unknown[] = [];
  server.use(
    http.get("/api/me", () => HttpResponse.json(client)),
    http.get("/api/me/bookings", () => HttpResponse.json(bookings)),
    http.post("/api/me/bookings/:id/cancel", () => replace({ ...upcoming, status: "cancelled" })),
    http.post("/api/me/bookings/:id/reschedule", async ({ request }) => {
      const body = (await request.json()) as { start: string };
      calls.push(body);
      return replace({ ...upcoming, start: body.start });
    }),
  );
  return calls;
}

function item(text: string) {
  const node = screen.getByText(text).closest("li");
  if (!node) throw new Error(`No booking ${text}`);
  return within(node);
}

describe("my bookings", () => {
  it("splits upcoming and past bookings and locks late changes", async () => {
    renderSite("/my");
    mockAccount([upcoming, locked, past]);
    expect(await screen.findByRole("region", { name: "Предстоящие" })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Прошедшие и отменённые" })).toBeInTheDocument();
    expect(screen.getByText("Иван,", { exact: false })).toHaveTextContent("+7 999 123-45-67");

    const late = item("чт, 10 дек · 10:00");
    expect(late.getByRole("button", { name: "Отменить" })).toBeDisabled();
    expect(late.getByRole("button", { name: "Перенести" })).toHaveAccessibleDescription(
      /можно было до чт, 10 дек · 08:00.*\+7 495 123-45-67/,
    );
    expect(item("вт, 1 дек · 10:00").queryByRole("button")).toBeNull();
    expect(item("вт, 1 дек · 10:00").getByText("пришёл")).toBeInTheDocument();
  });

  it("cancels a booking after confirmation", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    mockAccount([upcoming]);
    await user.click(await screen.findByRole("button", { name: "Отменить" }));
    await user.click(screen.getByRole("button", { name: "Не отменять" }));
    await user.click(screen.getByRole("button", { name: "Отменить" }));
    await user.click(screen.getByRole("button", { name: "Да, отменить" }));
    expect(await screen.findByText("отменена")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Прошедшие и отменённые" })).toBeInTheDocument();
  });

  it("shows why a cancellation was refused", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    mockAccount([upcoming]);
    server.use(
      http.post("/api/me/bookings/:id/cancel", () =>
        HttpResponse.json(
          { code: "change_window_closed", message: "До записи меньше 2 часов" },
          { status: 400 },
        ),
      ),
    );
    await user.click(await screen.findByRole("button", { name: "Отменить" }));
    await user.click(screen.getByRole("button", { name: "Да, отменить" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("До записи меньше 2 часов");
  });
});

describe("rescheduling a booking", () => {
  it("reschedules to a new time with the same barber", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    const calls = mockAccount([upcoming]);
    await user.click(await screen.findByRole("button", { name: "Перенести" }));
    await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
    await user.click(await screen.findByRole("button", { name: "11:00" }));
    await user.click(screen.getByRole("button", { name: "Перенести на пт, 11 дек · 11:00" }));
    expect(await screen.findByRole("button", { name: "Перенести" })).toBeInTheDocument();
    expect(calls).toEqual([{ start: "2026-12-11T11:00:00+03:00", barber_id: 1 }]);
  });

  it("keeps the form open when the new time is already taken", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    mockAccount([upcoming]);
    server.use(
      http.post("/api/me/bookings/:id/reschedule", () =>
        HttpResponse.json({ code: "slot_taken", message: "Занято" }, { status: 409 }),
      ),
    );
    await user.click(await screen.findByRole("button", { name: "Перенести" }));
    await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
    await user.click(await screen.findByRole("button", { name: "11:00" }));
    await user.click(screen.getByRole("button", { name: /Перенести на/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Это время только что заняли");
    await user.click(screen.getByRole("button", { name: "Не переносить" }));
    expect(screen.getByRole("button", { name: "Перенести" })).toBeInTheDocument();
  });
});

describe("account access", () => {
  it("signs out and offers to sign in again", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    mockAccount([]);
    expect(await screen.findByText("Записей пока нет.")).toBeInTheDocument();
    server.use(http.post("/api/auth/logout", () => new HttpResponse(null, { status: 204 })));
    await user.click(screen.getByRole("button", { name: "Выйти" }));
    expect(
      await screen.findByRole("heading", { name: "Вход по номеру телефона" }),
    ).toBeInTheDocument();
  });

  it("signs in with a phone code", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    server.use(
      http.get("/api/me", unauthorized),
      http.get("/api/me/bookings", () => HttpResponse.json([upcoming])),
      http.post("/api/auth/phone/request", () =>
        HttpResponse.json({ request_id: "r1", expires_at: "", demo_code: null }),
      ),
      http.post("/api/auth/phone/confirm", () => HttpResponse.json(client)),
    );
    await user.type(await screen.findByLabelText("Имя"), "Иван");
    await user.type(screen.getByLabelText("Телефон"), "9991234567");
    expect(screen.queryByLabelText(/Комментарий/)).toBeNull();
    await user.click(screen.getByRole("button", { name: "Получить код" }));
    expect(screen.queryByText(/Демо/)).toBeNull();
    await user.type(await screen.findByLabelText("Код из SMS"), "1234");
    await user.click(screen.getByRole("button", { name: "Войти" }));
    expect(await screen.findByRole("region", { name: "Предстоящие" })).toBeInTheDocument();
  });

  it("reports a refused code request", async () => {
    const user = userEvent.setup();
    renderSite("/my");
    server.use(
      http.post("/api/auth/phone/request", () =>
        HttpResponse.json({ code: "too_many_requests", message: "Слишком часто" }, { status: 429 }),
      ),
    );
    await user.type(await screen.findByLabelText("Имя"), "Иван");
    await user.type(screen.getByLabelText("Телефон"), "9991234567");
    await user.click(screen.getByRole("button", { name: "Получить код" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Слишком часто");
  });
});
