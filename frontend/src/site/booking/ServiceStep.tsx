import { useServices } from "../../api/public";
import { formatDuration } from "../../shared/format";
import { QueryView } from "../ui/QueryView";
import { Step } from "../ui/Step";
import { servicePrice } from "./summary";

interface Props {
  barberId: number | null;
  value: number | null;
  onChange: (serviceId: number) => void;
}

export function ServiceStep({ barberId, value, onChange }: Props) {
  const services = useServices(barberId);
  return (
    <Step id="service" title="Выберите услугу">
      <QueryView
        query={services}
        loading="Загружаем услуги…"
        isEmpty={(list) => list.length === 0}
        empty={<p>Услуги пока не добавлены.</p>}
      >
        {(list) => (
          <ul className="service-list" aria-label="Услуги">
            {list.map((service) => (
              <li key={service.id}>
                <button
                  type="button"
                  className="plate service-row"
                  aria-pressed={service.id === value}
                  onClick={() => {
                    onChange(service.id);
                  }}
                >
                  <span className="service-row__name">{service.name}</span>{" "}
                  <span className="service-row__duration num">
                    {formatDuration(service.duration_min)}
                  </span>{" "}
                  <span className="service-row__price num">{servicePrice(service)}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </QueryView>
    </Step>
  );
}
