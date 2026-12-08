import { errorMessage, useCancelBooking } from "../../api/account";
import type { Booking } from "../../api/types";
import { formatDateTime } from "../../shared/format";

interface Props {
  booking: Booking;
  onDone: () => void;
}

export function CancelConfirm({ booking, onDone }: Props) {
  const cancel = useCancelBooking();
  return (
    <div className="my__panel" role="group" aria-label="Отмена записи">
      <p>
        Отменить запись на <span className="num">{formatDateTime(booking.start)}</span>?
      </p>
      {cancel.isError && (
        <p className="notice" role="alert">
          {errorMessage(cancel.error)}
        </p>
      )}
      <div className="my__actions">
        <button
          type="button"
          className="plate plate--danger"
          disabled={cancel.isPending}
          onClick={() => {
            cancel.mutate(booking.id, { onSuccess: onDone });
          }}
        >
          Да, отменить
        </button>
        <button type="button" className="plate" onClick={onDone}>
          Не отменять
        </button>
      </div>
    </div>
  );
}
