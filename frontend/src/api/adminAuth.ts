import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";

import { adminKeys } from "./adminKeys";
import type { LoginBody } from "./adminTypes";
import { api, ApiError } from "./client";
import type { DemoAccount, StaffUser } from "./types";

async function fetchMe(signal: AbortSignal): Promise<StaffUser | null> {
  try {
    return await api<StaffUser>("/admin/auth/me", { signal });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

/** The signed-in staff member, or null when there is no staff session. */
export function useStaffMe() {
  return useQuery({
    queryKey: adminKeys.me,
    queryFn: ({ signal }) => fetchMe(signal),
    retry: false,
    staleTime: Infinity,
  });
}

export function useDemoAccounts() {
  return useQuery({
    queryKey: adminKeys.demoAccounts,
    queryFn: ({ signal }) => api<DemoAccount[]>("/admin/auth/demo-accounts", { signal }),
    staleTime: Infinity,
  });
}

export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: LoginBody) => api<StaffUser>("/admin/auth/login", { method: "POST", body }),
    onSuccess: (user) => {
      queryClient.removeQueries({ queryKey: adminKeys.all, predicate: isPrivate });
      queryClient.setQueryData(adminKeys.me, user);
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api<undefined>("/admin/auth/logout", { method: "POST" }),
    onSettled: () => {
      queryClient.removeQueries({ queryKey: adminKeys.all, predicate: isPrivate });
      queryClient.setQueryData(adminKeys.me, null);
    },
  });
}

/** Forgets the session after the server answered 401 to any admin request. */
export function useSessionExpired() {
  const queryClient = useQueryClient();
  return useCallback(() => {
    queryClient.setQueryData(adminKeys.me, null);
  }, [queryClient]);
}

function isPrivate(query: { queryKey: readonly unknown[] }): boolean {
  const key = query.queryKey[1];
  return key !== "me" && key !== "demo-accounts";
}
