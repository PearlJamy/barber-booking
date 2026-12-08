import { useBarbers } from "../../api/public";
import { LEVEL_LABEL } from "../../shared/format";

interface Props {
  barberIds: readonly number[];
  value: number | null;
  onChange: (barberId: number | null) => void;
}

export function WhoPicker({ barberIds, value, onChange }: Props) {
  const barbers = useBarbers();
  const free = (barbers.data ?? []).filter((barber) => barberIds.includes(barber.id));
  return (
    <>
      <div className="choice-row" role="group" aria-label="Мастер">
        <button
          type="button"
          className="plate"
          aria-pressed={value === null}
          onClick={() => {
            onChange(null);
          }}
        >
          Любой
        </button>
        {free.map((barber) => (
          <button
            key={barber.id}
            type="button"
            className="plate"
            aria-pressed={barber.id === value}
            aria-describedby={`who-level-${String(barber.id)}`}
            onClick={() => {
              onChange(barber.id);
            }}
          >
            {barber.name}{" "}
            <span id={`who-level-${String(barber.id)}`} className="plate__hint" aria-hidden="true">
              {LEVEL_LABEL[barber.level]}
            </span>
          </button>
        ))}
      </div>
      <p className="hint">
        «Любой» — запишем к мастеру, у которого в этот день больше свободного времени.
      </p>
    </>
  );
}
