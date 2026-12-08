import { useQueryClient } from "@tanstack/react-query";

import { errorMessage, useCreateBooking, useMe } from "../../api/account";
import { ApiError } from "../../api/client";
import { publicKeys } from "../../api/keys";
import type { Booking } from "../../api/types";
import { bookingReducer, toNewBooking } from "./state";
import type { BookingUrlApi } from "./useBookingUrl";

const SLOT_ERRORS = new Set(["slot_taken", "no_free_barber", "outside_schedule", "too_late"]);

export const SLOT_TAKEN_MESSAGE =
  "Это время только что заняли. Мы обновили расписание — выберите другое время.";

function noticeFor(error: unknown): string {
  if (error instanceof ApiError && error.code === "slot_taken") return SLOT_TAKEN_MESSAGE;
  return errorMessage(error, "Не получилось записаться. Попробуйте ещё раз.");
}

export function useSubmitBooking(url: BookingUrlApi) {
  const queryClient = useQueryClient();
  const me = useMe();
  const create = useCreateBooking();
  const { state, stage, go } = url;
  const cleared = bookingReducer(state, { type: "clearTime" });

  const onError = (error: unknown) => {
    if (error instanceof ApiError && error.status === 401) {
      queryClient.setQueryData(publicKeys.me, null);
      if (stage !== "confirm") go(state, "confirm", { entry: { fromPick: true } });
      return;
    }
    const slotGone = error instanceof ApiError && SLOT_ERRORS.has(error.code);
    go(slotGone ? cleared : state, "pick", {
      replace: true,
      entry: { notice: noticeFor(error) },
    });
  };

  const onSuccess = (booking: Booking) => {
    go(cleared, "done", { replace: true, entry: { booking } });
  };

  const book = (comment: string) => {
    const body = toNewBooking(state, comment);
    if (!body) return;
    create.mutate(body, { onSuccess, onError });
  };

  const start = () => {
    if (me.data) book("");
    else go(state, "confirm", { entry: { fromPick: true } });
  };

  const again = () => {
    create.reset();
    go(state, "pick");
  };

  return { busy: create.isPending, meReady: !me.isPending, start, book, again };
}
