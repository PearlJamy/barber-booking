import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, ApiError } from "./client";
import { publicKeys } from "./keys";
import type { Booking, Client, NewBooking, PhoneChallenge } from "./types";

export async function fetchMe(signal?: AbortSignal): Promise<Client | null> {
  try {
    return await api<Client>("/me", signal ? { signal } : {});
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export function useMe() {
  return useQuery({ queryKey: publicKeys.me, queryFn: ({ signal }) => fetchMe(signal) });
}

export function useMyBookings() {
  return useQuery({
    queryKey: publicKeys.myBookings,
    queryFn: ({ signal }) => api<Booking[]>("/me/bookings", { signal }),
  });
}

export function useRequestCode() {
  return useMutation({
    mutationFn: (phone: string) =>
      api<PhoneChallenge>("/auth/phone/request", { method: "POST", body: { phone } }),
  });
}

export interface ConfirmCode {
  request_id: string;
  code: string;
  name: string;
}

export function useConfirmCode() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ConfirmCode) => api<Client>("/auth/phone/confirm", { method: "POST", body }),
    onSuccess: (client) => {
      queryClient.setQueryData(publicKeys.me, client);
      void queryClient.invalidateQueries({ queryKey: publicKeys.myBookings });
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api<undefined>("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      queryClient.setQueryData(publicKeys.me, null);
      queryClient.removeQueries({ queryKey: publicKeys.myBookings });
    },
  });
}

function useBookingMutation<V>(request: (variables: V) => Promise<Booking>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: request,
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: publicKeys.availability });
      void queryClient.invalidateQueries({ queryKey: publicKeys.myBookings });
      void queryClient.invalidateQueries({ queryKey: publicKeys.barbers, exact: true });
    },
  });
}

export function useCreateBooking() {
  return useBookingMutation((body: NewBooking) =>
    api<Booking>("/bookings", { method: "POST", body }),
  );
}

export function useCancelBooking() {
  return useBookingMutation((id: number) =>
    api<Booking>(`/me/bookings/${String(id)}/cancel`, { method: "POST" }),
  );
}

export interface Reschedule {
  id: number;
  start: string;
  barber_id: number | null;
}

export function useRescheduleBooking() {
  return useBookingMutation(({ id, ...body }: Reschedule) =>
    api<Booking>(`/me/bookings/${String(id)}/reschedule`, { method: "POST", body }),
  );
}

export function icsUrl(bookingId: number): string {
  return `/api/me/bookings/${String(bookingId)}/ics`;
}

export function errorMessage(
  error: unknown,
  fallback = "Что-то пошло не так. Попробуйте ещё раз.",
): string {
  return error instanceof ApiError ? error.message : fallback;
}
