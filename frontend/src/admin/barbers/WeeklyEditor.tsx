import { useState, type SubmitEvent } from "react";

import { useSaveWeekly } from "../../api/adminCatalog";
import type { WeeklyShift } from "../../api/types";
import { WEEKDAYS } from "../lib/time";
import { MutationError } from "../ui/states";
import { rowError, toRows, toWeekly, type DayRow } from "./weekly";

interface WeeklyEditorProps {
  barberId: number;
  weekly: WeeklyShift[];
  editable: boolean;
}

function DayLine({
  label,
  row,
  editable,
  onChange,
}: {
  label: string;
  row: DayRow;
  editable: boolean;
  onChange: (row: DayRow) => void;
}) {
  const error = rowError(row);
  return (
    <tr>
      <th scope="row">{label}</th>
      <td>
        <label className="check">
          <input
            type="checkbox"
            checked={row.on}
            disabled={!editable}
            onChange={(e) => {
              onChange({ ...row, on: e.target.checked });
            }}
          />
          {row.on ? "работает" : "выходной"}
        </label>
      </td>
      {(["start", "end"] as const).map((key) => (
        <td key={key} className="table__num">
          <input
            type="time"
            step={900}
            className="input input--compact num"
            aria-label={`${label}: ${key === "start" ? "начало" : "конец"}`}
            value={row[key]}
            disabled={!editable || !row.on}
            onChange={(e) => {
              onChange({ ...row, [key]: e.target.value });
            }}
          />
        </td>
      ))}
      <td className="table__error">{error}</td>
    </tr>
  );
}

export function WeeklyEditor({ barberId, weekly, editable }: WeeklyEditorProps) {
  const save = useSaveWeekly(barberId);
  const [rows, setRows] = useState(() => toRows(weekly));
  const invalid = rows.some((row) => rowError(row) !== null);
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    if (!invalid) save.mutate(toWeekly(rows));
  };
  return (
    <form className="section" onSubmit={submit} aria-labelledby="weekly-title">
      <h2 id="weekly-title">Шаблон недели</h2>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th scope="col">День</th>
              <th scope="col">Смена</th>
              <th scope="col" className="table__num">
                Начало
              </th>
              <th scope="col" className="table__num">
                Конец
              </th>
              <th scope="col">
                <span className="visually-hidden">Ошибки</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, weekday) => (
              <DayLine
                key={WEEKDAYS[weekday]}
                label={WEEKDAYS[weekday] ?? ""}
                row={row}
                editable={editable}
                onChange={(next) => {
                  setRows((current) => current.map((r, i) => (i === weekday ? next : r)));
                }}
              />
            ))}
          </tbody>
        </table>
      </div>
      <MutationError error={save.error} />
      {editable && (
        <div className="button-row">
          <button
            type="submit"
            className="plate plate--primary plate--compact"
            disabled={invalid || save.isPending}
          >
            Сохранить неделю
          </button>
          {save.isSuccess && (
            <p role="status" className="muted">
              Шаблон сохранён.
            </p>
          )}
        </div>
      )}
    </form>
  );
}
