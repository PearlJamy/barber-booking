import { useState } from "react";

import { errorMessage, useRescheduleBooking } from "../../api/account";
import { ApiError } from "../../api/client";
import type { Booking, Slot } from "../../api/types";
import { dateKey, formatDateTime } from "../../shared/format";
import { DayPicker } from "../booking/DayPicker";
import { TimePicker } from "../booking/TimePicker";
import { SLOT_TAKEN_MESSAGE } from "../booking/useSubmitBooking";

interface Props {
  booking: Booking;
  onDone: () => void;
}

function messageFor(error: unknown): string {
  if (error instanceof ApiError && error.code === "slot_taken") return SLOT_TAKEN_MESSAGE;
  return errorMessage(error);
}

export function RescheduleForm({ booking, onDone }: Props) {
  const [date, setDate] = useState<string | null>(null);
  const [slot, setSlot] = useState<Slot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const reschedule = useRescheduleBooking();
  const serviceId = booking.service.id;
  const barberId = booking.barber.id;

  const submit = (picked: Slot) => {
    setError(null);
    reschedule.mutate(
      { id: booking.id, start: picked.start, barber_id: barberId },
      {
        onSuccess: onDone,
        onError: (e) => {
          setSlot(null);
          setError(messageFor(e));
        },
      },
    );
  };

  return (
    <div className="my__panel" role="group" aria-label="Перенос записи">
      <p className="hint">{`Новое время у мастера ${booking.barber.name}`}</p>
      <DayPicker
        serviceId={serviceId}
        barberId={barberId}
        value={date}
        onChange={(day) => {
          setDate(day);
          setSlot(null);
        }}
      />
      {date && (
        <TimePicker
          serviceId={serviceId}
          barberId={barberId}
          date={date}
          today={dateKey(new Date())}
          value={slot?.start ?? null}
          onChange={setSlot}
        />
      )}
      {error && (
        <p className="notice" role="alert">
          {error}
        </p>
      )}
      <div className="my__actions">
        {slot && (
          <button
            type="button"
            className="plate plate--primary"
            disabled={reschedule.isPending}
            onClick={() => {
              submit(slot);
            }}
          >
            <span className="num">{`Перенести на ${formatDateTime(slot.start)}`}</span>
          </button>
        )}
        <button type="button" className="plate" onClick={onDone}>
          Не переносить
        </button>
      </div>
    </div>
  );
}
