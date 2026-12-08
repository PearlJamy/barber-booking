import { useState, type SubmitEvent } from "react";

import type { StatsRange } from "../../api/adminTypes";

const PRESETS = [7, 30, 90] as const;

export type Period = { preset: number } | { custom: StatsRange };

interface PeriodPickerProps {
  period: Period;
  range: StatsRange;
  onChange: (period: Period) => void;
}

export function PeriodPicker({ period, range, onChange }: PeriodPickerProps) {
  const [from, setFrom] = useState(range.date_from);
  const [to, setTo] = useState(range.date_to);
  const invalid = !from || !to || to < from;
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    if (!invalid) onChange({ custom: { date_from: from, date_to: to } });
  };
  return (
    <div className="filters">
      <div className="button-row" role="group" aria-label="Период">
        {PRESETS.map((days) => (
          <button
            key={days}
            type="button"
            className="plate plate--compact"
            aria-pressed={"preset" in period && period.preset === days}
            onClick={() => {
              onChange({ preset: days });
            }}
          >
            {days} дней
          </button>
        ))}
      </div>
      <form className="filters__custom" onSubmit={submit} aria-label="Свой период">
        <input
          type="date"
          className="input input--compact num"
          aria-label="С"
          value={from}
          onChange={(e) => {
            setFrom(e.target.value);
          }}
        />
        <span aria-hidden="true">–</span>
        <input
          type="date"
          className="input input--compact num"
          aria-label="По"
          value={to}
          onChange={(e) => {
            setTo(e.target.value);
          }}
        />
        <button
          type="submit"
          className="plate plate--compact"
          aria-pressed={"custom" in period}
          disabled={invalid}
        >
          Показать
        </button>
      </form>
    </div>
  );
}
