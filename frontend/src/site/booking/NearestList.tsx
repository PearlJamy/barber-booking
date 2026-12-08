import { useNearest } from "../../api/public";
import type { NearestSlot } from "../../api/types";
import { formatDay, formatPrice, formatTime, LEVEL_LABEL } from "../../shared/format";
import { QueryView } from "../ui/QueryView";
import { groupByDay } from "./nearest";
import { type DateRange, partHours } from "./range";

interface Props {
  serviceId: number;
  range: DateRange;
  selected: { start: string; barberId: number | null } | null;
  onPick: (slot: NearestSlot) => void;
  onWiden: () => void;
}

function Empty({ onWiden }: { onWiden: () => void }) {
  return (
    <>
      <p>В этом диапазоне окон нет.</p>
      <button type="button" className="plate" onClick={onWiden}>
        Расширить на день
      </button>
    </>
  );
}

export function NearestList({ serviceId, range, selected, onPick, onWiden }: Props) {
  const nearest = useNearest({
    service_id: serviceId,
    date_from: range.from,
    date_to: range.to,
    ...partHours(range.part),
  });
  const first = nearest.data?.[0];
  return (
    <QueryView
      query={nearest}
      loading="Ищем свободные окна…"
      isEmpty={(list) => list.length === 0}
      empty={<Empty onWiden={onWiden} />}
    >
      {(list) =>
        groupByDay(list).map(([day, slots]) => (
          <div key={day} className="nearest-day">
            <h3 className="nearest-day__title num">{formatDay(day)}</h3>
            <ul className="nearest-list">
              {slots.map((slot) => (
                <li key={`${slot.start}-${String(slot.barber.id)}`}>
                  <button
                    type="button"
                    className="plate nearest-row"
                    aria-pressed={
                      selected?.start === slot.start && selected.barberId === slot.barber.id
                    }
                    onClick={() => {
                      onPick(slot);
                    }}
                  >
                    <span className="nearest-row__time num">{formatTime(slot.start)}</span>{" "}
                    <span>{`${slot.barber.name} (${LEVEL_LABEL[slot.barber.level]})`}</span>{" "}
                    <span className="nearest-row__price num">{formatPrice(slot.price)}</span>{" "}
                    {slot === first && <span className="tag">ближайшее</span>}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ))
      }
    </QueryView>
  );
}
