import { useEffect, useRef, useState, type SubmitEvent } from "react";

interface InlineNumberProps {
  value: number;
  label: string;
  format: (value: number) => string;
  onSave: (value: number, done: () => void) => void;
  editable: boolean;
  pending?: boolean;
  step?: number;
  min?: number;
}

/** A table cell value that the owner can click to edit in place. */
export function InlineNumber(props: InlineNumberProps) {
  const { value, label, format, onSave, editable, pending = false, step = 1, min = 0 } = props;
  const [draft, setDraft] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const editing = draft !== null;
  useEffect(() => {
    if (!editing) return;
    input.current?.focus();
    input.current?.select();
  }, [editing]);
  if (!editable) return <span className="num">{format(value)}</span>;
  if (draft === null) {
    return (
      <button
        type="button"
        className="cell-edit num"
        aria-label={`${label}: ${format(value)}, изменить`}
        onClick={() => {
          setDraft(String(value));
        }}
      >
        {format(value)}
      </button>
    );
  }
  const parsed = Number(draft.replace(",", "."));
  const valid = draft.trim() !== "" && Number.isFinite(parsed) && parsed >= min;
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    if (valid) {
      onSave(parsed, () => {
        setDraft(null);
      });
    }
  };
  return (
    <form className="cell-form" onSubmit={submit}>
      <input
        ref={input}
        className="input input--compact num"
        type="number"
        inputMode="decimal"
        aria-label={label}
        aria-invalid={!valid}
        step={step}
        min={min}
        value={draft}
        onChange={(e) => {
          setDraft(e.target.value);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") setDraft(null);
        }}
      />
      <button type="submit" className="link-button" disabled={!valid || pending}>
        Сохранить
      </button>
      <button
        type="button"
        className="link-button"
        onClick={() => {
          setDraft(null);
        }}
      >
        Отмена
      </button>
    </form>
  );
}
