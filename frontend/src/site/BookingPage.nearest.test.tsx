import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import type { NearestSlot } from "../api/types";
import { server } from "../test/server";
import { nearest, priceText } from "../test/site/fixtures";
import { renderSite } from "../test/site/render";

function mockNearest(answer: (query: URLSearchParams) => NearestSlot[]) {
  const queries: URLSearchParams[] = [];
  server.use(
    http.get("/api/availability/nearest", ({ request }) => {
      const query = new URL(request.url).searchParams;
      queries.push(query);
      return HttpResponse.json(answer(query));
    }),
  );
  return queries;
}

async function openNearest(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: "Ближайшее окно" }));
  await user.click(await screen.findByRole("button", { name: /Борода/ }));
}

describe("booking the nearest free window", () => {
  it("lists windows by day and takes the barber and price from the row", async () => {
    const user = userEvent.setup();
    renderSite("/");
    const queries = mockNearest(() => nearest);
    await openNearest(user);

    expect(screen.getByRole("heading", { name: "Когда удобно" })).toHaveFocus();
    expect(await screen.findByRole("heading", { name: "чт, 10 дек" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "пт, 11 дек" })).toBeInTheDocument();
    const rows = screen.getAllByRole("button", { name: /\d\d:\d\d .+₽/ });
    expect(rows[0]).toHaveTextContent("ближайшее");
    expect(rows[1]).not.toHaveTextContent("ближайшее");
    expect(queries[0]?.get("date_from")).toBe("2026-12-10");
    expect(queries[0]?.get("date_to")).toBe("2026-12-10");
    expect(queries[0]?.get("limit")).toBe("30");

    await user.click(screen.getByRole("button", { name: /15:00 Олег Петров/ }));
    const summary = within(screen.getByRole("complementary", { name: "Ваша запись" }));
    expect(summary.getByText("Олег Петров")).toBeInTheDocument();
    expect(summary.getByText(priceText(3200))).toBeInTheDocument();
    expect(summary.getByText("пт, 11 дек · 15:00")).toBeInTheDocument();
  });

  it("filters by days and time of day", async () => {
    const user = userEvent.setup();
    renderSite("/");
    const queries = mockNearest(() => nearest);
    await openNearest(user);

    await user.click(screen.getByRole("button", { name: "Выходные" }));
    await user.click(screen.getByRole("button", { name: /Вечер/ }));
    await screen.findByRole("heading", { name: "чт, 10 дек" });
    const last = queries.at(-1);
    expect(last?.get("date_from")).toBe("2026-12-12");
    expect(last?.get("date_to")).toBe("2026-12-13");
    expect(last?.get("time_from")).toBe("17:00");
    expect(last?.get("time_to")).toBe("22:00");

    await user.click(screen.getByRole("button", { name: "Свой диапазон" }));
    fireEvent.change(screen.getByLabelText("По"), { target: { value: "2026-12-20" } });
    await waitFor(() => {
      expect(queries.at(-1)?.get("date_to")).toBe("2026-12-20");
    });
    fireEvent.change(screen.getByLabelText("С"), { target: { value: "2026-12-21" } });
    expect(screen.getByLabelText("По")).toHaveValue("2026-12-21");
  });

  it("offers to widen an empty range by a day", async () => {
    const user = userEvent.setup();
    renderSite("/");
    const queries = mockNearest((query) => (query.get("date_to") === "2026-12-11" ? nearest : []));
    await openNearest(user);

    expect(await screen.findByText("В этом диапазоне окон нет.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Расширить на день" }));
    expect(await screen.findByRole("heading", { name: "чт, 10 дек" })).toBeInTheDocument();
    expect(queries.at(-1)?.get("date_to")).toBe("2026-12-11");
    expect(screen.getByRole("button", { name: "Свой диапазон" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });
});
