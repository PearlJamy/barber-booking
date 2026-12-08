import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { adminKeys } from "./adminKeys";
import type { BarberPatch, NewBarberBody, NewScheduleException, ServicePatch } from "./adminTypes";
import { api } from "./client";
import type {
  AdminBarber,
  AdminService,
  BarberSchedule,
  LevelRate,
  Pricing,
  ScheduleException,
  WeeklyShift,
} from "./types";

export function useAdminBarbers() {
  return useQuery({
    queryKey: adminKeys.barbers,
    queryFn: ({ signal }) => api<AdminBarber[]>("/admin/barbers", { signal }),
  });
}

function useInvalidate(...keys: (readonly unknown[])[]) {
  const queryClient = useQueryClient();
  return () => Promise.all(keys.map((queryKey) => queryClient.invalidateQueries({ queryKey })));
}

export function useCreateBarber() {
  const invalidate = useInvalidate(adminKeys.barbers, adminKeys.journals);
  return useMutation({
    mutationFn: (body: NewBarberBody) =>
      api<AdminBarber>("/admin/barbers", { method: "POST", body }),
    onSuccess: invalidate,
  });
}

export function useUpdateBarber() {
  const invalidate = useInvalidate(adminKeys.barbers, adminKeys.journals, adminKeys.pricing);
  return useMutation({
    mutationFn: ({ id, patch }: { id: number; patch: BarberPatch }) =>
      api<AdminBarber>(`/admin/barbers/${String(id)}`, { method: "PATCH", body: patch }),
    onSuccess: invalidate,
  });
}

const schedulePath = (barberId: number) => `/admin/barbers/${String(barberId)}/schedule`;

export function useSchedule(barberId: number) {
  return useQuery({
    queryKey: adminKeys.schedule(barberId),
    queryFn: ({ signal }) => api<BarberSchedule>(schedulePath(barberId), { signal }),
  });
}

export function useSaveWeekly(barberId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (weekly: WeeklyShift[]) =>
      api<BarberSchedule>(`${schedulePath(barberId)}/weekly`, {
        method: "PUT",
        body: { weekly },
      }),
    onSuccess: (schedule) => {
      queryClient.setQueryData(adminKeys.schedule(barberId), schedule);
      return queryClient.invalidateQueries({ queryKey: adminKeys.journals });
    },
  });
}

export function useAddException(barberId: number) {
  const invalidate = useInvalidate(adminKeys.schedule(barberId), adminKeys.journals);
  return useMutation({
    mutationFn: (body: NewScheduleException) =>
      api<ScheduleException>(`${schedulePath(barberId)}/exceptions`, { method: "POST", body }),
    onSuccess: invalidate,
  });
}

export function useDeleteException(barberId: number) {
  const invalidate = useInvalidate(adminKeys.schedule(barberId), adminKeys.journals);
  return useMutation({
    mutationFn: (exceptionId: number) =>
      api<undefined>(`${schedulePath(barberId)}/exceptions/${String(exceptionId)}`, {
        method: "DELETE",
      }),
    onSuccess: invalidate,
  });
}

export function usePricing() {
  return useQuery({
    queryKey: adminKeys.pricing,
    queryFn: ({ signal }) => api<Pricing>("/admin/pricing", { signal }),
  });
}

export function useUpdateService() {
  const invalidate = useInvalidate(adminKeys.pricing);
  return useMutation({
    mutationFn: ({ id, patch }: { id: number; patch: ServicePatch }) =>
      api<AdminService>(`/admin/services/${String(id)}`, { method: "PATCH", body: patch }),
    onSuccess: invalidate,
  });
}

export function useUpdateLevel() {
  const invalidate = useInvalidate(adminKeys.pricing);
  return useMutation({
    mutationFn: ({ level, multiplier }: LevelRate) =>
      api<LevelRate>(`/admin/levels/${level}`, { method: "PUT", body: { multiplier } }),
    onSuccess: invalidate,
  });
}

export interface OverrideChange {
  barberId: number;
  serviceId: number;
  price: number | null;
}

export function useSetOverride() {
  const invalidate = useInvalidate(adminKeys.pricing);
  return useMutation({
    mutationFn: ({ barberId, serviceId, price }: OverrideChange) =>
      api<undefined>(`/admin/barbers/${String(barberId)}/prices/${String(serviceId)}`, {
        method: "PUT",
        body: { price },
      }),
    onSuccess: invalidate,
  });
}
