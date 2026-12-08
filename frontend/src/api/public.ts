import { skipToken, useQuery } from "@tanstack/react-query";

import { api, withQuery } from "./client";
import { type NearestParams, publicKeys } from "./keys";
import type { Barber, DayAvailability, NearestSlot, Service, Shop, Slot } from "./types";

const NEAREST_LIMIT = 30;

export function useShop() {
  return useQuery({
    queryKey: publicKeys.shop,
    queryFn: ({ signal }) => api<Shop>("/shop", { signal }),
    staleTime: Infinity,
  });
}

export function useBarbers() {
  return useQuery({
    queryKey: publicKeys.barbers,
    queryFn: ({ signal }) => api<Barber[]>("/barbers", { signal }),
  });
}

export function useBarber(slug: string) {
  return useQuery({
    queryKey: publicKeys.barber(slug),
    queryFn: ({ signal }) => api<Barber>(`/barbers/${encodeURIComponent(slug)}`, { signal }),
    retry: false,
  });
}

export function useServices(barberId: number | null) {
  return useQuery({
    queryKey: publicKeys.services(barberId),
    queryFn: ({ signal }) =>
      api<Service[]>(withQuery("/services", { barber_id: barberId }), { signal }),
  });
}

export function useDays(serviceId: number | null, barberId: number | null) {
  return useQuery({
    queryKey: publicKeys.days(serviceId, barberId),
    queryFn:
      serviceId === null
        ? skipToken
        : ({ signal }) =>
            api<DayAvailability[]>(
              withQuery("/availability/days", { service_id: serviceId, barber_id: barberId }),
              { signal },
            ),
  });
}

export function useSlots(serviceId: number | null, date: string | null, barberId: number | null) {
  return useQuery({
    queryKey: publicKeys.slots(serviceId, date, barberId),
    queryFn:
      serviceId === null || date === null
        ? skipToken
        : ({ signal }) =>
            api<Slot[]>(
              withQuery("/availability/slots", {
                service_id: serviceId,
                date,
                barber_id: barberId,
              }),
              { signal },
            ),
  });
}

export function useNearest(params: NearestParams | null) {
  return useQuery({
    queryKey: publicKeys.nearest(params),
    queryFn:
      params === null
        ? skipToken
        : ({ signal }) =>
            api<NearestSlot[]>(
              withQuery("/availability/nearest", { ...params, limit: NEAREST_LIMIT }),
              { signal },
            ),
  });
}
