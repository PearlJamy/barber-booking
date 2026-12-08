import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import type { NewBooking } from "../api/types";
import { server } from "../test/server";
import { client, makeBooking, priceText } from "../test/site/fixtures";
import { renderSite } from "../test/site/render";

function summary() {
  return within(screen.getByRole("complementary", { name: "Ваша запись" }));
}

function mockVerification(sentBookings: NewBooking[]) {
  server.use(
    http.post("/api/auth/phone/request", async ({ request }) => {
      expect(await request.json()).toEqual({ phone: "+79991234567" });
      return HttpResponse.json({ request_id: "r1", expires_at: "", demo_code: "1234" });
    }),
    http.post("/api/auth/phone/confirm", async ({ request }) => {
      const body = (await request.json()) as { code: string; name: string };
      if (body.code !== "1234") {
        return HttpResponse.json({ code: "wrong_code", message: "Неверный код" }, { status: 400 });
      }
      expect(body.name).toBe("Иван");
      return HttpResponse.json(client);
    }),
    http.post("/api/bookings", async ({ request }) => {
      sentBookings.push((await request.json()) as NewBooking);
      const barber = { id: 2, name: "Олег Петров", level: "top" as const };
      return HttpResponse.json(makeBooking({ barber, price: 3200 }), { status: 201 });
    }),
  );
}

describe("booking with any free barber", () => {
  it("shows who is free and prices the choice", async () => {
    const user = userEvent.setup();
    renderSite("/");
    await user.click(await screen.findByRole("button", { name: "Любой мастер" }));
    await user.click(await screen.findByRole("button", { name: /Мужская стрижка/ }));
    expect(screen.getByRole("button", { name: /Мужская стрижка/ })).toHaveTextContent(
      priceText(2000).replace(" ₽", ""),
    );
    await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
    expect(screen.getByRole("button", { name: "сб, 12 дек" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "пн, 14 дек, нет окон" })).toBeDisabled();
    await user.click(await screen.findByRole("button", { name: "11:00 свободно 2" }));

    expect(screen.getByRole("heading", { name: "Кто свободен в 11:00" })).toHaveFocus();
    expect(screen.getByRole("button", { name: "Любой" })).toHaveAttribute("aria-pressed", "true");
    expect(summary().getByText("любой свободный")).toBeInTheDocument();
    expect(summary().getByText("2 000–3 200 ₽".replace(/ /g, " "))).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Олег Петров" }));
    expect(await summary().findByText(priceText(3200))).toBeInTheDocument();
    expect(summary().getByText("Олег Петров")).toBeInTheDocument();
  });

  it("verifies the phone with the demo code and then books", async () => {
    const user = userEvent.setup();
    const sent: NewBooking[] = [];
    renderSite("/");
    mockVerification(sent);
    await user.click(await screen.findByRole("button", { name: "Любой мастер" }));
    await user.click(await screen.findByRole("button", { name: /Мужская стрижка/ }));
    await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
    await user.click(await screen.findByRole("button", { name: "11:00 свободно 2" }));
    await user.click(summary().getByRole("button", { name: "Записаться" }));

    expect(screen.getByRole("heading", { name: "Подтвердите номер" })).toHaveFocus();
    await user.click(screen.getByRole("button", { name: "Получить код" }));
    expect(screen.getByLabelText("Имя")).toHaveAccessibleDescription(
      "Напишите, как к вам обращаться",
    );
    expect(screen.getByLabelText("Телефон")).toHaveAttribute("aria-invalid", "true");

    await user.type(screen.getByLabelText("Имя"), "Иван");
    await user.type(screen.getByLabelText("Телефон"), "89991234567");
    expect(screen.getByLabelText("Телефон")).toHaveValue("+7 999 123-45-67");
    expect(screen.getByLabelText("Телефон")).toHaveAttribute("inputmode", "tel");
    await user.type(screen.getByLabelText(/Комментарий/), "Без воды");
    await user.click(screen.getByRole("button", { name: "Получить код" }));

    const demo = await screen.findByText(/Демо: код/);
    expect(demo).toHaveTextContent("Демо: код 1234 — в реальном салоне придёт SMS");
    await user.click(screen.getByRole("button", { name: "Подтвердить и записаться" }));
    expect(screen.getByLabelText("Код из SMS")).toHaveAccessibleDescription(
      "Введите 4 цифры из SMS",
    );
    await user.type(screen.getByLabelText("Код из SMS"), "0000");
    await user.click(screen.getByRole("button", { name: "Подтвердить и записаться" }));
    expect(await screen.findByText("Неверный код")).toBeInTheDocument();

    await user.clear(screen.getByLabelText("Код из SMS"));
    await user.type(screen.getByLabelText("Код из SMS"), "1234");
    await user.click(screen.getByRole("button", { name: "Подтвердить и записаться" }));

    expect(await screen.findByRole("heading", { name: "пт, 11 дек, 11:00" })).toBeInTheDocument();
    expect(screen.getByText("Олег Петров, арт-директор")).toBeInTheDocument();
    expect(sent).toEqual([
      { service_id: 10, barber_id: null, start: makeBooking().start, comment: "Без воды" },
    ]);
  });
});

describe("leaving the phone step", () => {
  it("lets the client go back from the phone step and change the number", async () => {
    const user = userEvent.setup();
    renderSite("/");
    mockVerification([]);
    await user.click(await screen.findByRole("button", { name: "Любой мастер" }));
    await user.click(await screen.findByRole("button", { name: /Борода/ }));
    await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
    await user.click(await screen.findByRole("button", { name: "11:30 свободно 1" }));
    await user.click(summary().getByRole("button", { name: "Записаться" }));
    await user.type(screen.getByLabelText("Имя"), "Иван");
    await user.type(screen.getByLabelText("Телефон"), "9991234567");
    await user.click(screen.getByRole("button", { name: "Получить код" }));
    await user.click(await screen.findByRole("button", { name: "Отправить код ещё раз" }));
    await user.click(screen.getByRole("button", { name: "Изменить номер" }));
    expect(screen.getByLabelText("Телефон")).toHaveValue("+7 999 123-45-67");
    await user.click(screen.getByRole("button", { name: "Назад к выбору времени" }));
    expect(screen.getByRole("button", { name: "11:30 свободно 1" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });
});
