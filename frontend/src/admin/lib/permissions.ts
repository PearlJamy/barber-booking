import type { StaffRole } from "../../api/types";

export type Permission =
  | "journal.view"
  | "journal.all"
  | "booking.create"
  | "booking.cancel"
  | "barbers.view"
  | "barbers.edit"
  | "schedule.edit"
  | "pricing.view"
  | "pricing.edit"
  | "stats.view";

const STAFF: Permission[] = [
  "journal.view",
  "journal.all",
  "booking.create",
  "booking.cancel",
  "barbers.view",
  "schedule.edit",
  "pricing.view",
  "stats.view",
];

const GRANTS: Record<StaffRole, ReadonlySet<Permission>> = {
  owner: new Set<Permission>([...STAFF, "barbers.edit", "pricing.edit"]),
  admin: new Set<Permission>(STAFF),
  barber: new Set<Permission>(["journal.view"]),
};

export function can(role: StaffRole, permission: Permission): boolean {
  return GRANTS[role].has(permission);
}

export const ROLE_LABEL: Record<StaffRole, string> = {
  owner: "Владелец",
  admin: "Администратор",
  barber: "Мастер",
};
