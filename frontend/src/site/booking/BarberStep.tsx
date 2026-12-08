import { useBarbers } from "../../api/public";
import { QueryView } from "../ui/QueryView";
import { Step } from "../ui/Step";
import { BarberCard } from "./BarberCard";

interface Props {
  value: number | null;
  onChange: (barberId: number) => void;
}

export function BarberStep({ value, onChange }: Props) {
  const barbers = useBarbers();
  return (
    <Step id="barber" title="Выберите мастера">
      <QueryView
        query={barbers}
        loading="Загружаем мастеров…"
        isEmpty={(list) => list.length === 0}
        empty={<p>Сейчас нет мастеров, к которым можно записаться.</p>}
      >
        {(list) => (
          <div className="barber-grid" role="group" aria-label="Мастера">
            {list.map((barber) => (
              <BarberCard
                key={barber.id}
                barber={barber}
                selected={barber.id === value}
                onSelect={() => {
                  onChange(barber.id);
                }}
              />
            ))}
          </div>
        )}
      </QueryView>
    </Step>
  );
}
