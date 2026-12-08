import { createContext, use } from "react";

import type { StaffUser } from "../../api/types";
import { can, type Permission } from "../lib/permissions";

export const StaffContext = createContext<StaffUser | null>(null);

export function useStaff(): StaffUser {
  const user = use(StaffContext);
  if (!user) throw new Error("useStaff must be used inside the admin shell");
  return user;
}

export function useCan(permission: Permission): boolean {
  return can(useStaff().role, permission);
}
