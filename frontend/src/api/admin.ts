import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { adminKeys } from "./adminKeys";
import type { NewStaffBooking, StaffStatusChange, StatsRange } from "./adminTypes";
import { api, withQuery } from "./client";
import type { Journal, JournalBooking, Stats } from "./types";

export function useJournal(date: string) {
  return useQuery({
    queryKey: adminKeys.journal(date),
    queryFn: ({ signal }) => api<Journal>(withQuery("/admin/journal", { date }), { signal }),
  });
}

export function useCreateStaffBooking() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: NewStaffBooking) =>
      api<JournalBooking>("/admin/bookings", { method: "POST", body }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: adminKeys.journals }),
  });
}

export function useChangeBookingStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: number; status: StaffStatusChange }) =>
      api<JournalBooking>(`/admin/bookings/${String(id)}/status`, {
        method: "POST",
        body: { status },
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: adminKeys.journals }),
  });
}

export function useStats(range: StatsRange) {
  return useQuery({
    queryKey: adminKeys.stats(range),
    queryFn: ({ signal }) => api<Stats>(withQuery("/admin/stats", { ...range }), { signal }),
    placeholderData: (previous) => previous,
  });
}
