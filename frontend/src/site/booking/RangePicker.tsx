import { addDays } from "../../shared/format";
import { DAY_PARTS, DAY_PRESETS, type DateRange, type DayPart, type DayPreset } from "./range";

interface CustomProps {
  range: DateRange;
  min: string;
  max: string;
  onChange: (from: string, to: string) => void;
}

function CustomDates({ range, min, max, onChange }: CustomProps) {
  return (
    <div className="range__custom">
      <label className="field">
        <span className="field__label">С</span>
        <input
          className="field__input num"
          type="date"
          min={min}
          max={max}
          value={range.from}
          onChange={(event) => {
            if (event.target.value) onChange(event.target.value, range.to);
          }}
        />
      </label>
      <label className="field">
        <span className="field__label">По</span>
        <input
          className="field__input num"
          type="date"
          min={range.from}
          max={max}
          value={range.to}
          onChange={(event) => {
            if (event.target.value) onChange(range.from, event.target.value);
          }}
        />
      </label>
    </div>
  );
}

interface Props {
  range: DateRange;
  today: string;
  horizonDays: number;
  onPreset: (preset: Exclude<DayPreset, "custom">) => void;
  onCustom: (from: string, to: string) => void;
  onPart: (part: DayPart) => void;
}

export function RangePicker({ range, today, horizonDays, onPreset, onCustom, onPart }: Props) {
  const customOpen = range.preset === "custom";
  return (
    <div className="range">
      <div className="choice-row" role="group" aria-label="Дни">
        {DAY_PRESETS.map((preset) => (
          <button
            key={preset.id}
            type="button"
            className="plate"
            aria-pressed={range.preset === preset.id}
            onClick={() => {
              onPreset(preset.id);
            }}
          >
            {preset.label}
          </button>
        ))}
        <button
          type="button"
          className="plate"
          aria-pressed={customOpen}
          onClick={() => {
            onCustom(range.from, range.to);
          }}
        >
          Свой диапазон
        </button>
      </div>
      {customOpen && (
        <CustomDates
          range={range}
          min={today}
          max={addDays(today, horizonDays - 1)}
          onChange={onCustom}
        />
      )}
      <div className="choice-row" role="group" aria-label="Время суток">
        {DAY_PARTS.map((part) => (
          <button
            key={part.id}
            type="button"
            className="plate"
            aria-pressed={range.part === part.id}
            onClick={() => {
              onPart(part.id);
            }}
          >
            {part.label}
            {part.from && " "}
            {part.from && (
              <span className="plate__hint num">{`${part.from}–${part.to ?? ""}`}</span>
            )}
          </button>
        ))}
      </div>
    </div>
  );
}
