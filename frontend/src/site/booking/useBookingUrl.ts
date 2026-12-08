import { useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router";

import { useBarbers, useServices } from "../../api/public";
import type { Booking } from "../../api/types";
import { dateKey } from "../../shared/format";
import { type BookingAction, bookingReducer, type BookingState, visibleSteps } from "./state";
import { fromSearch, pruneUnknown, type Stage, toSearch } from "./url";

/** Data that belongs to one history entry but must not be shareable through the link. */
export interface EntryState {
  notice?: string;
  booking?: Booking;
  /** The confirm entry was pushed on top of the picking one, so "back" can pop it. */
  fromPick?: boolean;
}

export interface GoOptions {
  replace?: boolean;
  entry?: EntryState;
}

/** A choice that opens a step or fills the time gets its own history entry; tweaks replace it. */
function isProgress(a: BookingState, b: BookingState): boolean {
  if (a.mode !== b.mode || visibleSteps(a).join() !== visibleSteps(b).join()) return true;
  return a.time === null && b.time !== null;
}

/**
 * Keeps the booking wizard in the URL: every new step is a history entry, so the browser's
 * back/forward walk the steps, a reload restores them and a link to "/" starts over.
 */
export function useBookingUrl(initialBarberId: number | null) {
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const [now] = useState(Date.now);
  const today = dateKey(new Date(now));
  const parsed = fromSearch(params, { today, now, initialBarberId });
  const entry = (location.state ?? {}) as EntryState;
  const booking = parsed.stage === "done" ? (entry.booking ?? null) : null;
  const barbers = useBarbers();
  const services = useServices(null);
  const state = pruneUnknown(parsed.state, barbers.data, services.data);
  const lost = parsed.stage === "done" ? !booking : state.time === null;
  const stage: Stage = parsed.stage !== "pick" && lost ? "pick" : parsed.stage;

  const go = (next: BookingState, nextStage: Stage, options: GoOptions = {}) => {
    const search = toSearch(next, nextStage, initialBarberId).toString();
    void navigate(
      { search: search ? `?${search}` : "" },
      { replace: options.replace ?? false, state: options.entry ?? null },
    );
  };

  const dispatch = (action: BookingAction) => {
    const next = bookingReducer(state, action);
    if (next !== state) go(next, "pick", { replace: !isProgress(state, next) });
  };

  const back = () => {
    if (entry.fromPick) void navigate(-1);
    else go(state, "pick", { replace: true });
  };

  return { state, stage, booking, notice: entry.notice ?? null, go, dispatch, back };
}

export type BookingUrlApi = ReturnType<typeof useBookingUrl>;
