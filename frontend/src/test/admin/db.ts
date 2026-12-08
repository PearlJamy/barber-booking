import type {
  AdminBarber,
  BarberSchedule,
  DemoAccount,
  JournalBooking,
  LevelRate,
  Pricing,
  StaffRole,
  StaffUser,
  Stats,
} from "../../api/types";

export const USERS: Record<StaffRole, StaffUser> = {
  owner: { id: 1, login: "owner", name: "Ольга", role: "owner", barber_id: null },
  admin: { id: 2, login: "admin", name: "Марина", role: "admin", barber_id: null },
  barber: { id: 3, login: "artem", name: "Артём", role: "barber", barber_id: 1 },
};

export const DEMO_ACCOUNTS: DemoAccount[] = [
  { login: "owner", password: "owner-demo", role: "owner", name: "Ольга" },
  { login: "admin", password: "admin-demo", role: "admin", name: "Марина" },
  { login: "artem", password: "barber-demo", role: "barber", name: "Артём" },
];

const at = (date: string, time: string) => `${date}T${time}:00+03:00`;

function booking(
  id: number,
  barberId: number,
  date: string,
  from: string,
  to: string,
  extra: Partial<JournalBooking> = {},
): JournalBooking {
  return {
    id,
    barber_id: barberId,
    start: at(date, from),
    end: at(date, to),
    status: "confirmed",
    channel: "web",
    client: { id: id + 100, name: `Клиент ${String(id)}`, phone: "+79991234567" },
    service: { id: 1, name: "Мужская стрижка" },
    price: 2500,
    comment: "",
    ...extra,
  };
}

export function seedBookings(date: string): JournalBooking[] {
  return [
    booking(1, 1, date, "11:00", "11:45", {
      client: { id: 7, name: "Иван Петров", phone: "+79161112233" },
      comment: "Покороче на висках",
      channel: "telegram",
    }),
    booking(2, 1, date, "13:00", "13:45", {
      status: "cancelled",
      client: { id: 8, name: "Пётр Смирнов", phone: "+79160000000" },
    }),
    booking(3, 2, date, "12:00", "13:00", { status: "completed", price: 4000 }),
    booking(4, 2, date, "15:00", "15:30", { status: "no_show" }),
  ];
}

const LEVELS: LevelRate[] = [
  { level: "junior", multiplier: 1 },
  { level: "middle", multiplier: 1.3 },
  { level: "top", multiplier: 1.6 },
];

export function priced(base: number, levels: LevelRate[]) {
  const rate = (level: string) => levels.find((l) => l.level === level)?.multiplier ?? 1;
  const round = (m: number) => Math.round((base * m) / 50) * 50;
  return { junior: round(rate("junior")), middle: round(rate("middle")), top: round(rate("top")) };
}

export function seedPricing(): Pricing {
  return {
    levels: LEVELS.map((l) => ({ ...l })),
    services: [
      {
        id: 1,
        slug: "haircut",
        name: "Мужская стрижка",
        description: "",
        duration_min: 45,
        base_price: 2000,
        active: true,
        prices: priced(2000, LEVELS),
      },
      {
        id: 2,
        slug: "beard",
        name: "Борода",
        description: "",
        duration_min: 30,
        base_price: 1500,
        active: true,
        prices: priced(1500, LEVELS),
      },
    ],
    overrides: [{ barber_id: 2, service_id: 2, price: 2900 }],
  };
}

export function seedBarbers(): AdminBarber[] {
  return [
    {
      id: 1,
      slug: "artem",
      name: "Артём",
      level: "middle",
      bio: "",
      photo_url: null,
      active: true,
    },
    { id: 2, slug: "ilya", name: "Илья", level: "top", bio: "", photo_url: null, active: true },
    {
      id: 3,
      slug: "denis",
      name: "Денис",
      level: "junior",
      bio: "",
      photo_url: null,
      active: false,
    },
  ];
}

export function seedSchedule(): BarberSchedule {
  return {
    weekly: [0, 1, 2, 3, 4].map((weekday) => ({ weekday, start: "10:00", end: "20:00" })),
    exceptions: [
      {
        id: 1,
        kind: "vacation",
        date_from: "2026-12-20",
        date_to: "2026-12-27",
        start_time: null,
        end_time: null,
        note: "Новый год",
      },
    ],
  };
}

export function seedStats(from: string, to: string): Stats {
  return {
    date_from: from,
    date_to: to,
    revenue: {
      total: 120_000,
      previous_total: 100_000,
      by_day: [
        { date: from, amount: 50_000 },
        { date: to, amount: 70_000 },
      ],
    },
    bookings: { total: 50, completed: 40, cancelled: 6, no_show: 4 },
    no_show_rate: 0.08,
    utilization: [
      {
        barber: { id: 1, name: "Артём", level: "middle" },
        percent: 72,
        booked_min: 720,
        working_min: 1000,
      },
      {
        barber: { id: 2, name: "Илья", level: "top" },
        percent: 50,
        booked_min: 500,
        working_min: 1000,
      },
    ],
    channels: [
      { channel: "web", count: 30 },
      { channel: "telegram", count: 20 },
    ],
    top_services: [{ service_id: 1, name: "Мужская стрижка", count: 35, revenue: 87_500 }],
    clients: { new: 12, returning: 30 },
  };
}

export interface Db {
  user: StaffUser | null;
  bookings: JournalBooking[] | null;
  barbers: AdminBarber[];
  schedule: BarberSchedule;
  pricing: Pricing;
  stats: ((from: string, to: string) => Stats) | null;
}

export function createDb(role: StaffRole | null): Db {
  return {
    user: role ? USERS[role] : null,
    bookings: null,
    barbers: seedBarbers(),
    schedule: seedSchedule(),
    pricing: seedPricing(),
    stats: seedStats,
  };
}
