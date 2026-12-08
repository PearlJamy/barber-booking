import { addDays } from "../../shared/format";
import { formatLongDay } from "../lib/time";

interface DayPickerProps {
  date: string;
  today: string;
  onChange: (date: string) => void;
}

export function DayPicker({ date, today, onChange }: DayPickerProps) {
  return (
    <div className="daypicker" role="group" aria-label="День журнала">
      <button
        type="button"
        className="plate plate--compact"
        aria-label="Предыдущий день"
        onClick={() => {
          onChange(addDays(date, -1));
        }}
      >
        ←
      </button>
      <button
        type="button"
        className="plate plate--compact"
        onClick={() => {
          onChange(today);
        }}
      >
        Сегодня
      </button>
      <button
        type="button"
        className="plate plate--compact"
        aria-label="Следующий день"
        onClick={() => {
          onChange(addDays(date, 1));
        }}
      >
        →
      </button>
      <input
        type="date"
        className="input input--compact"
        aria-label="Дата"
        value={date}
        onChange={(e) => {
          if (e.target.value) onChange(e.target.value);
        }}
      />
      <p className="daypicker__label">{formatLongDay(date)}</p>
    </div>
  );
}
