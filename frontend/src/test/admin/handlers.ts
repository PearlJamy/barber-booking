import { http, HttpResponse } from "msw";

import type {
  NewScheduleException,
  NewStaffBooking,
  StaffStatusChange,
} from "../../api/adminTypes";
import type { BarberRef, JournalBooking, WeeklyShift } from "../../api/types";
import { DEMO_ACCOUNTS, priced, seedBookings, USERS, type Db } from "./db";

const forbidden = () =>
  HttpResponse.json({ code: "forbidden", message: "Недостаточно прав" }, { status: 403 });
const unauthorized = () =>
  HttpResponse.json({ code: "not_authenticated", message: "Войдите заново" }, { status: 401 });

function journalBarbers(db: Db): BarberRef[] {
  const active = db.barbers
    .filter((b) => b.active)
    .map(({ id, name, level }) => ({ id, name, level }));
  return db.user?.role === "barber" ? active.filter((b) => b.id === db.user?.barber_id) : active;
}

function bookingsFor(db: Db, date: string): JournalBooking[] {
  db.bookings ??= seedBookings(date);
  const own = db.user?.role === "barber" ? db.user.barber_id : null;
  return db.bookings.filter(
    (b) => b.start.startsWith(date) && (own === null || b.barber_id === own),
  );
}

const authHandlers = (db: Db) => [
  http.get("/api/admin/auth/me", () => (db.user ? HttpResponse.json(db.user) : unauthorized())),
  http.get("/api/admin/auth/demo-accounts", () => HttpResponse.json(DEMO_ACCOUNTS)),
  http.post("/api/admin/auth/login", async ({ request }) => {
    const body = (await request.json()) as { login: string; password: string };
    const account = DEMO_ACCOUNTS.find(
      (a) => a.login === body.login && a.password === body.password,
    );
    if (!account) {
      return HttpResponse.json(
        { code: "bad_credentials", message: "Неверный логин или пароль" },
        { status: 401 },
      );
    }
    db.user = USERS[account.role];
    return HttpResponse.json(db.user);
  }),
  http.post("/api/admin/auth/logout", () => {
    db.user = null;
    return new HttpResponse(null, { status: 204 });
  }),
];

const journalHandlers = (db: Db) => [
  http.get("/api/admin/journal", ({ request }) => {
    const date = new URL(request.url).searchParams.get("date") ?? "";
    const barbers = journalBarbers(db);
    return HttpResponse.json({
      date,
      barbers,
      working: barbers.map((b) => ({
        barber_id: b.id,
        intervals: [{ start: `${date}T10:00:00+03:00`, end: `${date}T20:00:00+03:00` }],
      })),
      bookings: bookingsFor(db, date),
    });
  }),
  http.post("/api/admin/bookings", async ({ request }) => {
    const body = (await request.json()) as NewStaffBooking;
    const created: JournalBooking = {
      id: 99,
      barber_id: body.barber_id,
      start: body.start,
      end: body.start.replace(
        /T\d{2}:\d{2}/,
        (t) => `T${String(Number(t.slice(1, 3)) + 1).padStart(2, "0")}${t.slice(3)}`,
      ),
      status: "confirmed",
      channel: "admin",
      client: { id: 500, name: body.client_name, phone: body.client_phone },
      service: { id: body.service_id, name: "Мужская стрижка" },
      price: 2600,
      comment: body.comment,
    };
    db.bookings = [...(db.bookings ?? []), created];
    return HttpResponse.json(created, { status: 201 });
  }),
  http.post("/api/admin/bookings/:id/status", async ({ params, request }) => {
    const { status } = (await request.json()) as { status: StaffStatusChange };
    const target = db.bookings?.find((b) => b.id === Number(params.id));
    if (!target)
      return HttpResponse.json(
        { code: "not_found", message: "Запись не найдена" },
        { status: 404 },
      );
    if (
      db.user?.role === "barber" &&
      (target.barber_id !== db.user.barber_id || status === "cancelled")
    )
      return forbidden();
    target.status = status;
    return HttpResponse.json(target);
  }),
];

const barberHandlers = (db: Db) => [
  http.get("/api/admin/barbers", () => HttpResponse.json(db.barbers)),
  http.post("/api/admin/barbers", async ({ request }) => {
    if (db.user?.role !== "owner") return forbidden();
    const body = (await request.json()) as Omit<
      (typeof db.barbers)[number],
      "id" | "photo_url" | "active"
    >;
    const created = { ...body, id: db.barbers.length + 1, photo_url: null, active: true };
    db.barbers.push(created);
    return HttpResponse.json(created, { status: 201 });
  }),
  http.patch("/api/admin/barbers/:id", async ({ params, request }) => {
    if (db.user?.role !== "owner") return forbidden();
    const patch = (await request.json()) as Partial<(typeof db.barbers)[number]>;
    db.barbers = db.barbers.map((b) => (b.id === Number(params.id) ? { ...b, ...patch } : b));
    return HttpResponse.json(db.barbers.find((b) => b.id === Number(params.id)));
  }),
  http.get("/api/admin/barbers/:id/schedule", () => HttpResponse.json(db.schedule)),
  http.put("/api/admin/barbers/:id/schedule/weekly", async ({ request }) => {
    const { weekly } = (await request.json()) as { weekly: WeeklyShift[] };
    db.schedule = { ...db.schedule, weekly };
    return HttpResponse.json(db.schedule);
  }),
  http.post("/api/admin/barbers/:id/schedule/exceptions", async ({ request }) => {
    const body = (await request.json()) as NewScheduleException;
    const created = { ...body, id: 100 + db.schedule.exceptions.length };
    db.schedule = { ...db.schedule, exceptions: [...db.schedule.exceptions, created] };
    return HttpResponse.json(created, { status: 201 });
  }),
  http.delete("/api/admin/barbers/:id/schedule/exceptions/:exceptionId", ({ params }) => {
    db.schedule = {
      ...db.schedule,
      exceptions: db.schedule.exceptions.filter((e) => e.id !== Number(params.exceptionId)),
    };
    return new HttpResponse(null, { status: 204 });
  }),
];

const pricingHandlers = (db: Db) => [
  http.get("/api/admin/pricing", () => HttpResponse.json(db.pricing)),
  http.patch("/api/admin/services/:id", async ({ params, request }) => {
    if (db.user?.role !== "owner") return forbidden();
    const patch = (await request.json()) as { base_price: number };
    const services = db.pricing.services.map((s) =>
      s.id === Number(params.id)
        ? { ...s, ...patch, prices: priced(patch.base_price, db.pricing.levels) }
        : s,
    );
    db.pricing = { ...db.pricing, services };
    return HttpResponse.json(services.find((s) => s.id === Number(params.id)));
  }),
  http.put("/api/admin/levels/:level", async ({ params, request }) => {
    const { multiplier } = (await request.json()) as { multiplier: number };
    const levels = db.pricing.levels.map((l) =>
      l.level === params.level ? { ...l, multiplier } : l,
    );
    const services = db.pricing.services.map((s) => ({
      ...s,
      prices: priced(s.base_price, levels),
    }));
    db.pricing = { ...db.pricing, levels, services };
    return HttpResponse.json(levels.find((l) => l.level === params.level));
  }),
  http.put("/api/admin/barbers/:id/prices/:serviceId", async ({ params, request }) => {
    const { price } = (await request.json()) as { price: number | null };
    const key = (o: { barber_id: number; service_id: number }) =>
      o.barber_id === Number(params.id) && o.service_id === Number(params.serviceId);
    const rest = db.pricing.overrides.filter((o) => !key(o));
    const overrides =
      price === null
        ? rest
        : [...rest, { barber_id: Number(params.id), service_id: Number(params.serviceId), price }];
    db.pricing = { ...db.pricing, overrides };
    return new HttpResponse(null, { status: 204 });
  }),
];

const statsHandlers = (db: Db) => [
  http.get("/api/admin/stats", ({ request }) => {
    const params = new URL(request.url).searchParams;
    if (!db.stats)
      return HttpResponse.json({ code: "boom", message: "Статистика недоступна" }, { status: 500 });
    return HttpResponse.json(db.stats(params.get("date_from") ?? "", params.get("date_to") ?? ""));
  }),
];

export function adminHandlers(db: Db) {
  return [
    ...authHandlers(db),
    ...journalHandlers(db),
    ...barberHandlers(db),
    ...pricingHandlers(db),
    ...statsHandlers(db),
  ];
}
