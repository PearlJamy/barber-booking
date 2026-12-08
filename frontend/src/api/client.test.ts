import { http, HttpResponse } from "msw";

import { server } from "../test/server";
import { api, ApiError, withQuery } from "./client";

describe("api", () => {
  it("returns parsed JSON", async () => {
    server.use(http.get("/api/ping", () => HttpResponse.json({ ok: true })));
    await expect(api<{ ok: boolean }>("/ping")).resolves.toEqual({ ok: true });
  });

  it("sends JSON bodies", async () => {
    server.use(
      http.post("/api/echo", async ({ request }) => HttpResponse.json(await request.json())),
    );
    await expect(api("/echo", { method: "POST", body: { a: 1 } })).resolves.toEqual({ a: 1 });
  });

  it("returns undefined for 204", async () => {
    server.use(http.delete("/api/thing", () => new HttpResponse(null, { status: 204 })));
    await expect(api("/thing", { method: "DELETE" })).resolves.toBeUndefined();
  });

  it("maps domain errors", async () => {
    server.use(
      http.post("/api/bookings", () =>
        HttpResponse.json({ code: "slot_taken", message: "Это время уже заняли" }, { status: 409 }),
      ),
    );
    const error = await api("/bookings", { method: "POST", body: {} }).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 409,
      code: "slot_taken",
      message: "Это время уже заняли",
    });
  });

  it("falls back on non-JSON errors", async () => {
    server.use(http.get("/api/down", () => new HttpResponse("Bad gateway", { status: 502 })));
    await expect(api("/down")).rejects.toMatchObject({ status: 502, code: "http_502" });
  });
});

describe("withQuery", () => {
  it("skips empty values", () => {
    expect(withQuery("/slots", { date: "2026-12-12", barber_id: null, n: 3 })).toBe(
      "/slots?date=2026-12-12&n=3",
    );
    expect(withQuery("/slots", {})).toBe("/slots");
  });
});
