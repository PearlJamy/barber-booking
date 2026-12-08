import { useState, type SubmitEvent } from "react";

import { useCreateStaffBooking } from "../../api/admin";
import type { BarberRef, JournalBooking, Pricing } from "../../api/types";
import { formatDuration, formatPrice, normalizePhone } from "../../shared/format";
import { shopInstant } from "../lib/time";
import { priceFor } from "../lib/pricing";
import { MutationError } from "../ui/states";
import { NewBookingFields, type Draft } from "./NewBookingFields";

interface NewBookingFormProps {
  date: string;
  barbers: BarberRef[];
  pricing: Pricing;
  onCreated: (booking: JournalBooking) => void;
}

function initialDraft(barbers: BarberRef[], pricing: Pricing): Draft {
  return {
    barberId: barbers[0]?.id ?? 0,
    serviceId: pricing.services.find((s) => s.active)?.id ?? 0,
    time: "12:00",
    name: "",
    phone: "",
    comment: "",
  };
}

export function NewBookingForm({ date, barbers, pricing, onCreated }: NewBookingFormProps) {
  const create = useCreateStaffBooking();
  const [draft, setDraft] = useState(() => initialDraft(barbers, pricing));
  const [phoneError, setPhoneError] = useState<string | null>(null);
  const barber = barbers.find((b) => b.id === draft.barberId);
  const service = pricing.services.find((s) => s.id === draft.serviceId);
  const price = barber && service ? priceFor(pricing, barber, service.id) : null;
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    const phone = normalizePhone(draft.phone);
    setPhoneError(phone ? null : "Введите телефон полностью: +7 и 10 цифр.");
    if (!phone) return;
    create.mutate(
      {
        service_id: draft.serviceId,
        barber_id: draft.barberId,
        start: shopInstant(date, draft.time),
        client_name: draft.name.trim(),
        client_phone: phone,
        comment: draft.comment.trim(),
      },
      { onSuccess: onCreated },
    );
  };
  return (
    <form className="form" onSubmit={submit}>
      <NewBookingFields
        draft={draft}
        barbers={barbers}
        services={pricing.services.filter((s) => s.active)}
        phoneError={phoneError}
        onChange={(patch) => {
          setDraft((current) => ({ ...current, ...patch }));
        }}
      />
      {service && price !== null && (
        <p className="form-note num">
          {formatDuration(service.duration_min)} · {formatPrice(price)}
        </p>
      )}
      <MutationError error={create.error} />
      <button type="submit" className="plate plate--primary" disabled={create.isPending}>
        Записать
      </button>
    </form>
  );
}
