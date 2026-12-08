import type { Stats } from "../../api/types";
import { formatPrice } from "../../shared/format";
import { averageUtilization, formatPercent, percent } from "./summary";
import { deltaPercent } from "./scale";

/** The display face draws the narrow space too tight, so the hero uses a full no-break space. */
function displayAmount(value: number): string {
  return formatPrice(value).replace(/\u202f/g, "\u00a0");
}

function Delta({ current, previous, days }: { current: number; previous: number; days: number }) {
  const delta = deltaPercent(current, previous);
  const period = `к предыдущим ${String(days)} дн.`;
  if (delta === null) return <p className="hero__delta">В предыдущем периоде выручки не было.</p>;
  const sign = delta > 0 ? "+" : delta < 0 ? "−" : "±";
  const tone = delta > 0 ? "hero__delta--up" : delta < 0 ? "hero__delta--down" : "";
  return (
    <p className={`hero__delta ${tone}`}>
      {sign}
      {formatPercent(Math.abs(delta))} {period}{" "}
      <span className="muted">(было {formatPrice(previous)})</span>
    </p>
  );
}

export function HeroRevenue({ stats, days }: { stats: Stats; days: number }) {
  return (
    <div className="hero">
      <p className="hero__label">Выручка за период</p>
      <p className="hero__value">{displayAmount(stats.revenue.total)}</p>
      <Delta current={stats.revenue.total} previous={stats.revenue.previous_total} days={days} />
    </div>
  );
}

export function SecondaryFigures({ stats }: { stats: Stats }) {
  const utilization = averageUtilization(stats.utilization);
  const figures = [
    {
      label: "Записи",
      value: String(stats.bookings.total),
      note: `пришли ${String(stats.bookings.completed)} · отменены ${String(stats.bookings.cancelled)}`,
    },
    {
      label: "Неявки",
      value: percent(stats.no_show_rate),
      note: `${String(stats.bookings.no_show)} не пришли`,
    },
    {
      label: "Клиенты",
      value: `${String(stats.clients.new)} / ${String(stats.clients.returning)}`,
      note: "новые / вернувшиеся",
    },
    {
      label: "Загрузка",
      value: utilization === null ? "—" : formatPercent(utilization),
      note: "в среднем по мастерам",
    },
  ];
  return (
    <dl className="figures">
      {figures.map((f) => (
        <div key={f.label} className="figures__item">
          <dt>{f.label}</dt>
          <dd className="figures__value">{f.value}</dd>
          <dd className="figures__note">{f.note}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Figures({ stats, days }: { stats: Stats; days: number }) {
  return (
    <div className="figures-block">
      <HeroRevenue stats={stats} days={days} />
      <SecondaryFigures stats={stats} />
    </div>
  );
}
