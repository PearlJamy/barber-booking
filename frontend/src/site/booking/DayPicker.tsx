import { useDays } from "../../api/public";
import type { DayAvailability } from "../../api/types";
import { formatDay } from "../../shared/format";
import { QueryView } from "../ui/QueryView";

interface Props {
  serviceId: number;
  barberId: number | null;
  value: string | null;
  onChange: (date: string) => void;
}

const noFreeDays = (days: DayAvailability[]) => !days.some((day) => day.has_slots);

export function DayPicker({ serviceId, barberId, value, onChange }: Props) {
  const days = useDays(serviceId, barberId);
  return (
    <QueryView
      query={days}
      loading="Загружаем расписание…"
      isEmpty={noFreeDays}
      empty={<p>В ближайшие две недели свободных окон нет.</p>}
    >
      {(list) => (
        <div className="day-strip" role="group" aria-label="Дни">
          {list.map((day) => {
            const [weekday = "", date = ""] = formatDay(day.date).split(", ");
            return (
              <button
                key={day.date}
                type="button"
                className="plate day-plate"
                aria-pressed={day.date === value}
                aria-label={
                  day.has_slots ? formatDay(day.date) : `${formatDay(day.date)}, нет окон`
                }
                disabled={!day.has_slots}
                onClick={() => {
                  onChange(day.date);
                }}
              >
                <span className="day-plate__weekday">{weekday}</span>
                <span className="day-plate__date num">{date}</span>
              </button>
            );
          })}
        </div>
      )}
    </QueryView>
  );
}
