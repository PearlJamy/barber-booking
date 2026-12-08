import { useQueryClient } from "@tanstack/react-query";
import { type Dispatch, useState } from "react";

import { errorMessage, useCreateBooking, useMe } from "../../api/account";
import { ApiError } from "../../api/client";
import { publicKeys } from "../../api/keys";
import type { Booking } from "../../api/types";
import { type BookingAction, type BookingState, toNewBooking } from "./state";

export type Stage = "pick" | "verify";

const SLOT_ERRORS = new Set(["slot_taken", "no_free_barber", "outside_schedule", "too_late"]);

export const SLOT_TAKEN_MESSAGE =
  "Это время только что заняли. Мы обновили расписание — выберите другое время.";

function noticeFor(error: unknown): string {
  if (error instanceof ApiError && error.code === "slot_taken") return SLOT_TAKEN_MESSAGE;
  return errorMessage(error, "Не получилось записаться. Попробуйте ещё раз.");
}

export function useSubmitBooking(state: BookingState, dispatch: Dispatch<BookingAction>) {
  const queryClient = useQueryClient();
  const me = useMe();
  const create = useCreateBooking();
  const [stage, setStage] = useState<Stage>("pick");
  const [notice, setNotice] = useState<string | null>(null);
  const [booking, setBooking] = useState<Booking | null>(null);

  const onError = (error: unknown) => {
    if (error instanceof ApiError && error.status === 401) {
      queryClient.setQueryData(publicKeys.me, null);
      setStage("verify");
      return;
    }
    if (error instanceof ApiError && SLOT_ERRORS.has(error.code)) dispatch({ type: "clearTime" });
    setNotice(noticeFor(error));
    setStage("pick");
  };

  const book = (comment: string) => {
    const body = toNewBooking(state, comment);
    if (!body) return;
    create.mutate(body, { onSuccess: setBooking, onError });
  };

  const start = () => {
    setNotice(null);
    if (me.data) book("");
    else setStage("verify");
  };

  const reset = () => {
    dispatch({ type: "clearTime" });
    setBooking(null);
    setStage("pick");
    create.reset();
  };

  return {
    stage,
    notice,
    booking,
    busy: create.isPending,
    meReady: !me.isPending,
    start,
    book,
    reset,
    back: () => {
      setStage("pick");
    },
  };
}
