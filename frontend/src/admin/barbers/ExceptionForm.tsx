import { useState, type SubmitEvent } from "react";

import { useAddException } from "../../api/adminCatalog";
import type { NewScheduleException } from "../../api/adminTypes";
import { MutationError } from "../ui/states";
import { ExceptionFields } from "./ExceptionFields";
import { exceptionError, normalizeException } from "./exceptions";

function emptyDraft(date: string): NewScheduleException {
  return {
    kind: "day_off",
    date_from: date,
    date_to: date,
    start_time: "13:00",
    end_time: "14:00",
    note: "",
  };
}

export function ExceptionForm({ barberId, today }: { barberId: number; today: string }) {
  const add = useAddException(barberId);
  const [draft, setDraft] = useState(() => emptyDraft(today));
  const [error, setError] = useState<string | null>(null);
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    const problem = exceptionError(draft);
    setError(problem);
    if (problem) return;
    add.mutate(normalizeException(draft), {
      onSuccess: () => {
        setDraft(emptyDraft(today));
      },
    });
  };
  return (
    <form className="form form--inline" onSubmit={submit} aria-label="Новое исключение">
      <ExceptionFields
        draft={draft}
        onChange={(patch) => {
          setDraft((current) => ({ ...current, ...patch }));
        }}
      />
      <button type="submit" className="plate plate--compact" disabled={add.isPending}>
        Добавить
      </button>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <MutationError error={add.error} />
    </form>
  );
}
