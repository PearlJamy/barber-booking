import type { NewScheduleException } from "../../api/adminTypes";
import type { ExceptionKind } from "../../api/types";
import { SelectField, TextField } from "../ui/Field";
import { KIND_LABEL, TIMED } from "./exceptions";

const KINDS = (Object.keys(KIND_LABEL) as ExceptionKind[]).map((kind) => ({
  value: kind,
  label: KIND_LABEL[kind],
}));

interface ExceptionFieldsProps {
  draft: NewScheduleException;
  onChange: (patch: Partial<NewScheduleException>) => void;
}

export function ExceptionFields({ draft, onChange }: ExceptionFieldsProps) {
  return (
    <>
      <SelectField
        label="Тип"
        value={draft.kind}
        options={KINDS}
        onValue={(kind) => {
          onChange({ kind });
        }}
      />
      <TextField
        label="С"
        type="date"
        className="num"
        value={draft.date_from}
        onValue={(date_from) => {
          onChange({ date_from });
        }}
      />
      <TextField
        label="По"
        type="date"
        className="num"
        value={draft.date_to}
        onValue={(date_to) => {
          onChange({ date_to });
        }}
      />
      {TIMED.has(draft.kind) && (
        <>
          <TextField
            label="Начало"
            type="time"
            step={900}
            className="num"
            value={draft.start_time ?? ""}
            onValue={(start_time) => {
              onChange({ start_time });
            }}
          />
          <TextField
            label="Конец"
            type="time"
            step={900}
            className="num"
            value={draft.end_time ?? ""}
            onValue={(end_time) => {
              onChange({ end_time });
            }}
          />
        </>
      )}
      <TextField
        label="Заметка"
        value={draft.note}
        onValue={(note) => {
          onChange({ note });
        }}
      />
    </>
  );
}
