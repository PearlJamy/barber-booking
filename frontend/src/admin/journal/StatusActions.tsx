import { useState } from "react";

import { useChangeBookingStatus } from "../../api/admin";
import type { StaffStatusChange } from "../../api/adminTypes";
import type { JournalBooking } from "../../api/types";
import { useCan, useStaff } from "../auth/StaffContext";
import { MutationError } from "../ui/states";

function useMayChange(booking: JournalBooking): boolean {
  const user = useStaff();
  return user.role !== "barber" || user.barber_id === booking.barber_id;
}

export function StatusActions({ booking }: { booking: JournalBooking }) {
  const change = useChangeBookingStatus();
  const mayChange = useMayChange(booking);
  const mayCancel = useCan("booking.cancel");
  const [confirming, setConfirming] = useState(false);
  if (booking.status !== "confirmed" || !mayChange) return null;
  const set = (status: StaffStatusChange) => {
    change.mutate({ id: booking.id, status });
  };
  return (
    <div className="panel__actions">
      <div className="button-row">
        <button
          type="button"
          className="plate plate--compact"
          disabled={change.isPending}
          onClick={() => {
            set("completed");
          }}
        >
          Пришёл
        </button>
        <button
          type="button"
          className="plate plate--compact"
          disabled={change.isPending}
          onClick={() => {
            set("no_show");
          }}
        >
          Не пришёл
        </button>
        {mayCancel && !confirming && (
          <button
            type="button"
            className="plate plate--compact plate--danger"
            onClick={() => {
              setConfirming(true);
            }}
          >
            Отменить
          </button>
        )}
      </div>
      {confirming && (
        <div className="confirm" role="group" aria-label="Подтверждение отмены">
          <p>Отменить запись? Клиент увидит отмену в личном кабинете.</p>
          <div className="button-row">
            <button
              type="button"
              className="plate plate--compact plate--danger"
              disabled={change.isPending}
              onClick={() => {
                set("cancelled");
              }}
            >
              Да, отменить
            </button>
            <button
              type="button"
              className="plate plate--compact"
              onClick={() => {
                setConfirming(false);
              }}
            >
              Не отменять
            </button>
          </div>
        </div>
      )}
      <MutationError error={change.error} />
    </div>
  );
}
