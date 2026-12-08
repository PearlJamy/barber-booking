import { useState } from "react";

import { useShop } from "../../api/public";
import type { Booking } from "../../api/types";
import { formatDateTime, formatPhone, formatPrice, STATUS_LABEL } from "../../shared/format";
import { useNow } from "../../shared/useNow";
import { CancelConfirm } from "./CancelConfirm";
import { RescheduleForm } from "./RescheduleForm";

type Panel = "none" | "cancel" | "reschedule";

function LockedNote({ booking }: { booking: Booking }) {
  const shop = useShop();
  return (
    <p id={`locked-${String(booking.id)}`} className="hint">
      Отменить или перенести запись можно было до{" "}
      <span className="num">{formatDateTime(booking.changeable_until)}</span>.
      {shop.data && (
        <>
          {" "}
          Если планы поменялись, позвоните:{" "}
          <span className="num">{formatPhone(shop.data.phone)}</span>.
        </>
      )}
    </p>
  );
}

function Actions({ booking, onOpen }: { booking: Booking; onOpen: (panel: Panel) => void }) {
  const locked = useNow() > Date.parse(booking.changeable_until);
  const describedBy = locked ? `locked-${String(booking.id)}` : undefined;
  return (
    <>
      <div className="my__actions">
        {(["reschedule", "cancel"] as const).map((panel) => (
          <button
            key={panel}
            type="button"
            className="plate"
            disabled={locked}
            aria-describedby={describedBy}
            onClick={() => {
              onOpen(panel);
            }}
          >
            {panel === "cancel" ? "Отменить" : "Перенести"}
          </button>
        ))}
      </div>
      {locked && <LockedNote booking={booking} />}
    </>
  );
}

export function BookingItem({ booking }: { booking: Booking }) {
  const [panel, setPanel] = useState<Panel>("none");
  const close = () => {
    setPanel("none");
  };
  const now = useNow();
  const active = booking.status === "confirmed" && Date.parse(booking.start) > now;
  return (
    <li className="my__item">
      <p className="my__when num">{formatDateTime(booking.start)}</p>
      <p>
        {`${booking.service.name} · ${booking.barber.name} · `}
        <span className="num">{formatPrice(booking.price)}</span>
      </p>
      <p className={`status status--${booking.status}`}>{STATUS_LABEL[booking.status]}</p>
      {active && panel === "none" && <Actions booking={booking} onOpen={setPanel} />}
      {panel === "cancel" && <CancelConfirm booking={booking} onDone={close} />}
      {panel === "reschedule" && <RescheduleForm booking={booking} onDone={close} />}
    </li>
  );
}
