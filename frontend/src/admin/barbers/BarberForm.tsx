import { useState, type SubmitEvent } from "react";

import { useCreateBarber, useUpdateBarber } from "../../api/adminCatalog";
import type { AdminBarber, BarberLevel } from "../../api/types";
import { LEVEL_LABEL } from "../../shared/format";
import { LEVELS } from "../lib/pricing";
import { Field, SelectField, TextField } from "../ui/Field";
import { MutationError } from "../ui/states";

const LEVEL_OPTIONS = LEVELS.map((level) => ({ value: level, label: LEVEL_LABEL[level] }));

interface Draft {
  name: string;
  slug: string;
  level: BarberLevel;
  bio: string;
  active: boolean;
}

const NEW_BARBER: Draft = { name: "", slug: "", level: "junior", bio: "", active: true };

function toDraft(barber: AdminBarber | null): Draft {
  if (!barber) return NEW_BARBER;
  const { name, slug, level, bio, active } = barber;
  return { name, slug, level, bio, active };
}

function useSave(barber: AdminBarber | null, onDone: () => void) {
  const create = useCreateBarber();
  const update = useUpdateBarber();
  const save = (draft: Draft) => {
    const fields = { name: draft.name.trim(), level: draft.level, bio: draft.bio.trim() };
    if (barber) {
      update.mutate(
        { id: barber.id, patch: { ...fields, active: draft.active } },
        { onSuccess: onDone },
      );
    } else {
      create.mutate({ ...fields, slug: draft.slug.trim() }, { onSuccess: onDone });
    }
  };
  return { save, mutation: barber ? update : create };
}

interface BarberFormProps {
  barber: AdminBarber | null;
  onDone: () => void;
}

export function BarberForm({ barber, onDone }: BarberFormProps) {
  const [draft, setDraft] = useState(() => toDraft(barber));
  const { save, mutation } = useSave(barber, onDone);
  const patch = (next: Partial<Draft>) => {
    setDraft((current) => ({ ...current, ...next }));
  };
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    save(draft);
  };
  return (
    <form className="form" onSubmit={submit}>
      <TextField
        label="Имя"
        required
        value={draft.name}
        onValue={(name) => {
          patch({ name });
        }}
      />
      {!barber && (
        <TextField
          label="Адрес страницы (латиницей)"
          required
          pattern="[a-z0-9-]+"
          value={draft.slug}
          onValue={(slug) => {
            patch({ slug });
          }}
        />
      )}
      <SelectField
        label="Уровень"
        value={draft.level}
        options={LEVEL_OPTIONS}
        onValue={(level) => {
          patch({ level });
        }}
      />
      <Field label="О мастере">
        {(id) => (
          <textarea
            id={id}
            className="input"
            rows={3}
            value={draft.bio}
            onChange={(e) => {
              patch({ bio: e.target.value });
            }}
          />
        )}
      </Field>
      {barber && (
        <label className="check">
          <input
            type="checkbox"
            checked={draft.active}
            onChange={(e) => {
              patch({ active: e.target.checked });
            }}
          />
          Показывать на сайте и принимать записи
        </label>
      )}
      <MutationError error={mutation.error} />
      <button type="submit" className="plate plate--primary" disabled={mutation.isPending}>
        {barber ? "Сохранить" : "Добавить"}
      </button>
    </form>
  );
}
