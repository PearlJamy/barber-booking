import type { StatsRange } from "./adminTypes";

export const adminKeys = {
  all: ["admin"] as const,
  me: ["admin", "me"] as const,
  demoAccounts: ["admin", "demo-accounts"] as const,
  journal: (date: string) => ["admin", "journal", date] as const,
  journals: ["admin", "journal"] as const,
  barbers: ["admin", "barbers"] as const,
  schedule: (barberId: number) => ["admin", "schedule", barberId] as const,
  pricing: ["admin", "pricing"] as const,
  stats: (range: StatsRange) => ["admin", "stats", range] as const,
};
