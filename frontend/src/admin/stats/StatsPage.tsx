import { useSearchParams } from "react-router";

import { useStats } from "../../api/admin";
import type { StatsRange } from "../../api/adminTypes";
import { Restricted } from "../auth/Restricted";
import { today as todayKey } from "../lib/time";
import { Empty, QueryView } from "../ui/states";
import { PeriodPicker, type Period } from "./PeriodPicker";
import { StatsView } from "./StatsView";
import { presetRange } from "./summary";
import "./stats.css";

function toRange(period: Period, today: string): StatsRange {
  return "preset" in period ? presetRange(period.preset, today) : period.custom;
}

const PRESETS = new Set([7, 30, 90]);
const DEFAULT_PRESET = 30;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

function parsePeriod(params: URLSearchParams): Period {
  const from = params.get("from") ?? "";
  const to = params.get("to") ?? "";
  if (DATE.test(from) && DATE.test(to) && from <= to) {
    return { custom: { date_from: from, date_to: to } };
  }
  const days = Number(params.get("days"));
  return { preset: PRESETS.has(days) ? days : DEFAULT_PRESET };
}

/** The period lives in `?days=` or `?from=&to=` so back/forward and reload keep it. */
function useStatsPeriod(): [Period, (period: Period) => void] {
  const [params, setParams] = useSearchParams();
  const setPeriod = (period: Period) => {
    if ("custom" in period) {
      setParams({ from: period.custom.date_from, to: period.custom.date_to });
    } else {
      setParams(period.preset === DEFAULT_PRESET ? {} : { days: String(period.preset) });
    }
  };
  return [parsePeriod(params), setPeriod];
}

function StatsSection() {
  const today = todayKey();
  const [period, setPeriod] = useStatsPeriod();
  const range = toRange(period, today);
  const stats = useStats(range);
  const widen = () => {
    setPeriod({ preset: 90 });
  };
  return (
    <section className="page">
      <header className="page__head">
        <h1>Статистика</h1>
      </header>
      <PeriodPicker
        key={`${range.date_from}:${range.date_to}`}
        period={period}
        range={range}
        onChange={setPeriod}
      />
      <div className="stats" aria-busy={stats.isPlaceholderData && stats.isFetching}>
        <QueryView query={stats} loading="Считаем статистику…">
          {(data) =>
            data.bookings.total === 0 && data.revenue.total === 0 ? (
              <Empty
                action={
                  <button type="button" className="plate plate--compact" onClick={widen}>
                    Показать 90 дней
                  </button>
                }
              >
                За этот период записей нет.
              </Empty>
            ) : (
              <StatsView stats={data} today={today} />
            )
          }
        </QueryView>
      </div>
    </section>
  );
}

export function StatsPage() {
  return (
    <Restricted permission="stats.view">
      <StatsSection />
    </Restricted>
  );
}
