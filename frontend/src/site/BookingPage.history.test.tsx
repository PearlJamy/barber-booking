import { act, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { DAY } from "../test/site/fixtures";
import { renderSite } from "../test/site/render";

const START = encodeURIComponent(`${DAY}T11:00:00+03:00`);
const END = encodeURIComponent(`${DAY}T12:00:00+03:00`);

function summary() {
  return within(screen.getByRole("complementary", { name: "Ваша запись" }));
}

function heading(name: string) {
  return screen.queryByRole("heading", { name });
}

async function pickUpToTime(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: /Артём/ }));
  await user.click(await screen.findByRole("button", { name: /Мужская стрижка/ }));
  await user.click(await screen.findByRole("button", { name: "пт, 11 дек" }));
  await user.click(await screen.findByRole("button", { name: "11:00" }));
}

describe("booking steps in the URL", () => {
  it("writes every step into the URL", async () => {
    const user = userEvent.setup();
    const { router } = renderSite("/");
    await pickUpToTime(user);
    const params = new URLSearchParams(router.state.location.search);
    expect(Object.fromEntries(params)).toMatchObject({ barber: "1", service: "10", date: DAY });
    expect(params.get("time")).toBe(`${DAY}T11:00:00+03:00`);
  });

  it("returns to the start from the brand link and drops the choice", async () => {
    const user = userEvent.setup();
    const { router } = renderSite("/");
    await pickUpToTime(user);
    await user.click(screen.getByRole("link", { name: "БарберПлюс" }));
    expect(router.state.location.search).toBe("");
    expect(heading("Выберите услугу")).not.toBeInTheDocument();
    expect(await screen.findByRole("button", { name: /Артём/ })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
    expect(summary().getByText("не выбрана")).toBeInTheDocument();
  });

  it("brings a barber's page back to the start too", async () => {
    const user = userEvent.setup();
    const { router } = renderSite("/barber/oleg");
    await user.click(await screen.findByRole("link", { name: "БарберПлюс" }));
    expect(router.state.location.pathname).toBe("/");
    expect(await screen.findByRole("button", { name: /Олег Петров/ })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });

  it("walks the steps with back and forward", async () => {
    const user = userEvent.setup();
    const { router } = renderSite("/");
    await pickUpToTime(user);

    await act(() => router.navigate(-1));
    expect(screen.getByRole("button", { name: "11:00" })).toHaveAttribute("aria-pressed", "false");
    await act(() => router.navigate(-1));
    expect(heading("Выберите время")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "пт, 11 дек" })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
    await act(() => router.navigate(-1));
    expect(heading("Выберите день")).not.toBeInTheDocument();
    await act(() => router.navigate(-1));
    expect(heading("Выберите услугу")).not.toBeInTheDocument();

    await act(() => router.navigate(1));
    expect(heading("Выберите услугу")).toBeInTheDocument();
    await act(() => router.navigate(1));
    expect(heading("Выберите день")).toBeInTheDocument();
  });
});

describe("reloading a booking link", () => {
  it("restores the step after a reload", async () => {
    renderSite(`/?barber=1&service=10&date=${DAY}&time=${START}&end=${END}`);
    expect(await screen.findByRole("button", { name: "11:00" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(summary().getByText("пт, 11 дек · 11:00")).toBeInTheDocument();
    expect(await summary().findByText("Мужская стрижка")).toBeInTheDocument();
  });

  it("rolls a stale link back to the nearest valid step", async () => {
    renderSite("/?barber=1&service=10&date=2026-12-01&step=confirm");
    expect(await screen.findByRole("heading", { name: "Выберите день" })).toBeInTheDocument();
    expect(heading("Выберите время")).not.toBeInTheDocument();
    expect(heading("Подтвердите номер")).not.toBeInTheDocument();
  });

  it("forgets a barber the shop does not have", async () => {
    renderSite("/?barber=99&service=10");
    expect(await screen.findByRole("button", { name: /Артём/ })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
    expect(heading("Выберите услугу")).not.toBeInTheDocument();
  });
});

describe("the phone check step", () => {
  it("makes the phone check a step of its own", async () => {
    const user = userEvent.setup();
    const { router } = renderSite("/");
    await pickUpToTime(user);
    await user.click(summary().getByRole("button", { name: "Записаться" }));
    expect(await screen.findByRole("heading", { name: "Подтвердите номер" })).toBeInTheDocument();
    expect(new URLSearchParams(router.state.location.search).get("step")).toBe("confirm");

    await act(() => router.navigate(-1));
    expect(heading("Подтвердите номер")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "11:00" })).toHaveAttribute("aria-pressed", "true");

    await act(() => router.navigate(1));
    await user.click(screen.getByRole("button", { name: "Назад к выбору времени" }));
    expect(heading("Подтвердите номер")).not.toBeInTheDocument();
    expect(router.state.location.search).not.toContain("step");
  });
});
