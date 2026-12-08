import type { AdminService, BarberRef } from "../../api/types";
import { Field, SelectField, TextField } from "../ui/Field";

export interface Draft {
  barberId: number;
  serviceId: number;
  time: string;
  name: string;
  phone: string;
  comment: string;
}

interface NewBookingFieldsProps {
  draft: Draft;
  barbers: BarberRef[];
  services: AdminService[];
  phoneError: string | null;
  onChange: (patch: Partial<Draft>) => void;
}

export function NewBookingFields({
  draft,
  barbers,
  services,
  phoneError,
  onChange,
}: NewBookingFieldsProps) {
  return (
    <>
      <SelectField
        label="Мастер"
        value={draft.barberId}
        options={barbers.map((b) => ({ value: b.id, label: b.name }))}
        onValue={(barberId) => {
          onChange({ barberId });
        }}
      />
      <SelectField
        label="Услуга"
        value={draft.serviceId}
        options={services.map((s) => ({ value: s.id, label: s.name }))}
        onValue={(serviceId) => {
          onChange({ serviceId });
        }}
      />
      <TextField
        label="Время"
        type="time"
        step={900}
        required
        className="num"
        value={draft.time}
        onValue={(time) => {
          onChange({ time });
        }}
      />
      <TextField
        label="Имя клиента"
        required
        autoComplete="off"
        value={draft.name}
        onValue={(name) => {
          onChange({ name });
        }}
      />
      <TextField
        label="Телефон"
        type="tel"
        inputMode="tel"
        required
        className="num"
        error={phoneError}
        value={draft.phone}
        onValue={(phone) => {
          onChange({ phone });
        }}
      />
      <Field label="Комментарий">
        {(id) => (
          <textarea
            id={id}
            className="input"
            rows={2}
            value={draft.comment}
            onChange={(e) => {
              onChange({ comment: e.target.value });
            }}
          />
        )}
      </Field>
    </>
  );
}
