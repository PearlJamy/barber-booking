import { useShop, useSlots } from "../../api/public";
import type { Slot } from "../../api/types";
import { formatTime } from "../../shared/format";
import { QueryView } from "../ui/QueryView";

interface Props {
  serviceId: number;
  barberId: number | null;
  date: string;
  today: string;
  value: string | null;
  showFreeCount?: boolean;
  onChange: (slot: Slot) => void;
}

function BusyUntil({ slots, date, today }: { slots: Slot[]; date: string; today: string }) {
  const shop = useShop();
  const first = slots[0];
  if (!first || date === today || !shop.data) return null;
  const firstTime = formatTime(first.start);
  if (firstTime <= shop.data.opens_at) return null;
  return <p className="time-grid__note num">до {firstTime} всё занято</p>;
}

export function TimePicker(props: Props) {
  const { serviceId, barberId, date, today, value, showFreeCount = false, onChange } = props;
  const slots = useSlots(serviceId, date, barberId);
  return (
    <QueryView
      query={slots}
      loading="Загружаем время…"
      isEmpty={(list) => list.length === 0}
      empty={<p>На этот день свободного времени нет. Выберите другой день.</p>}
    >
      {(list) => (
        <>
          <BusyUntil slots={list} date={date} today={today} />
          <div className="time-grid" role="group" aria-label="Время">
            {list.map((slot) => (
              <button
                key={slot.start}
                type="button"
                className="plate time-plate"
                aria-pressed={slot.start === value}
                onClick={() => {
                  onChange(slot);
                }}
              >
                <span className="num">{formatTime(slot.start)}</span>{" "}
                {showFreeCount && (
                  <span className="time-plate__count num">свободно {slot.barber_ids.length}</span>
                )}
              </button>
            ))}
          </div>
        </>
      )}
    </QueryView>
  );
}
