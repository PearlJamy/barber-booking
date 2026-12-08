import type { Mode } from "./state";

const MODES: { id: Mode; label: string; hint?: string }[] = [
  { id: "specific_barber", label: "К своему мастеру" },
  { id: "any_barber_at_time", label: "Любой мастер", hint: "больше свободных окон" },
  { id: "any_slot_in_range", label: "Ближайшее окно" },
];

interface Props {
  value: Mode;
  onChange: (mode: Mode) => void;
}

export function ModeSwitch({ value, onChange }: Props) {
  return (
    <div className="mode-switch" role="group" aria-label="Как записаться">
      {MODES.map((mode) => (
        <button
          key={mode.id}
          type="button"
          className="plate mode-switch__option"
          aria-pressed={value === mode.id}
          aria-describedby={mode.hint ? `mode-hint-${mode.id}` : undefined}
          onClick={() => {
            onChange(mode.id);
          }}
        >
          {mode.label}
          {mode.hint && (
            <span id={`mode-hint-${mode.id}`} className="plate__hint" aria-hidden="true">
              {mode.hint}
            </span>
          )}
        </button>
      ))}
    </div>
  );
}
