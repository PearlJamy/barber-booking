import { useState, type SubmitEvent } from "react";

import { useSetOverride } from "../../api/adminCatalog";
import type { AdminBarber, AdminService } from "../../api/types";
import { SelectField, TextField } from "../ui/Field";
import { MutationError } from "../ui/states";

interface OverrideFormProps {
  services: AdminService[];
  barbers: AdminBarber[];
}

export function OverrideForm({ services, barbers }: OverrideFormProps) {
  const setOverride = useSetOverride();
  const [barberId, setBarberId] = useState(barbers[0]?.id ?? 0);
  const [serviceId, setServiceId] = useState(services[0]?.id ?? 0);
  const [price, setPrice] = useState("");
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    setOverride.mutate(
      { barberId, serviceId, price: Number(price) },
      {
        onSuccess: () => {
          setPrice("");
        },
      },
    );
  };
  if (barbers.length === 0 || services.length === 0) return null;
  return (
    <form className="form form--inline" onSubmit={submit} aria-label="Новая персональная цена">
      <SelectField
        label="Мастер"
        value={barberId}
        options={barbers.map((b) => ({ value: b.id, label: b.name }))}
        onValue={setBarberId}
      />
      <SelectField
        label="Услуга"
        value={serviceId}
        options={services.map((s) => ({ value: s.id, label: s.name }))}
        onValue={setServiceId}
      />
      <TextField
        label="Цена, ₽"
        type="number"
        min={0}
        step={50}
        required
        className="num"
        value={price}
        onValue={setPrice}
      />
      <button type="submit" className="plate plate--compact" disabled={setOverride.isPending}>
        Задать цену
      </button>
      <MutationError error={setOverride.error} />
    </form>
  );
}
