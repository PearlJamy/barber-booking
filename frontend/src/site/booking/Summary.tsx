import { useBarbers, useServices, useShop } from "../../api/public";
import type { Service } from "../../api/types";
import { formatDateTime, formatDuration } from "../../shared/format";
import type { BookingState } from "./state";
import { barberLabel, priceBarberId, totalLabel } from "./summary";

const DEFAULT_CUTOFF_HOURS = 2;

interface Props {
  state: BookingState;
  showAction: boolean;
  busy: boolean;
  waiting: boolean;
  onSubmit: () => void;
}

function useSummary(state: BookingState) {
  const general = useServices(null);
  const exact = useServices(priceBarberId(state));
  const barbers = useBarbers();
  const service =
    exact.data?.find((s) => s.id === state.serviceId) ??
    general.data?.find((s) => s.id === state.serviceId);
  return {
    service,
    barber: barberLabel(state, barbers.data ?? []),
    total: totalLabel(state, service),
  };
}

interface ListProps {
  state: BookingState;
  service: Service | undefined;
  barber: string;
  total: string | null;
}

function SummaryList({ state, service, barber, total }: ListProps) {
  return (
    <dl className="summary__list">
      <dt>Услуга</dt>
      <dd>{service?.name ?? "не выбрана"}</dd>
      <dt>Мастер</dt>
      <dd>{barber}</dd>
      <dt>Когда</dt>
      <dd className="num">{state.time ? formatDateTime(state.time.start) : "не выбрано"}</dd>
      {service && (
        <>
          <dt>Длительность</dt>
          <dd className="num">{formatDuration(service.duration_min)}</dd>
        </>
      )}
      {total && (
        <>
          <dt>Итого</dt>
          <dd className="summary__total num">{total}</dd>
        </>
      )}
    </dl>
  );
}

export function Summary({ state, showAction, busy, waiting, onSubmit }: Props) {
  const shop = useShop();
  const { service, barber, total } = useSummary(state);
  const cutoff = shop.data?.cancel_cutoff_hours ?? DEFAULT_CUTOFF_HOURS;
  const ready = service !== undefined && state.time !== null;
  return (
    <aside className="summary" aria-labelledby="summary-title">
      <h2 id="summary-title" className="summary__title">
        Ваша запись
      </h2>
      <SummaryList state={state} service={service} barber={barber} total={total} />
      {showAction && (
        <>
          <p className="summary__policy">
            Отменить или перенести запись можно не позже чем за {cutoff} ч до начала.
          </p>
          <button
            type="button"
            className="plate plate--primary summary__action"
            disabled={!ready || busy || waiting}
            onClick={onSubmit}
          >
            {busy ? "Записываем…" : "Записаться"}
          </button>
        </>
      )}
    </aside>
  );
}
