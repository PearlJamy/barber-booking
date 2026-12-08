import { http, HttpResponse } from "msw";

import { barbers, days, nearest, servicesFor, shop, slots } from "./fixtures";

function barberParam(request: Request): number | null {
  const value = new URL(request.url).searchParams.get("barber_id");
  return value === null ? null : Number(value);
}

export const unauthorized = () =>
  HttpResponse.json({ code: "not_authenticated", message: "Войдите" }, { status: 401 });

export const siteHandlers = [
  http.get("/api/shop", () => HttpResponse.json(shop)),
  http.get("/api/barbers", () => HttpResponse.json(barbers)),
  http.get("/api/barbers/:slug", ({ params }) => {
    const barber = barbers.find((b) => b.slug === params.slug);
    return barber
      ? HttpResponse.json(barber)
      : HttpResponse.json(
          { code: "barber_not_found", message: "Мастер не найден" },
          { status: 404 },
        );
  }),
  http.get("/api/services", ({ request }) => HttpResponse.json(servicesFor(barberParam(request)))),
  http.get("/api/availability/days", () => HttpResponse.json(days)),
  http.get("/api/availability/slots", ({ request }) => {
    const barberId = barberParam(request);
    return HttpResponse.json(
      barberId === null ? slots : slots.filter((s) => s.barber_ids.includes(barberId)),
    );
  }),
  http.get("/api/availability/nearest", () => HttpResponse.json(nearest)),
  http.get("/api/me", unauthorized),
];
