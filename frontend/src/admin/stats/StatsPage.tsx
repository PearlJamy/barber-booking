import { useState } from "react";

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

function StatsSection() {
  const today = todayKey();
  const [period, setPeriod] = useState<Period>({ preset: 30 });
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
      <PeriodPicker period={period} range={range} onChange={setPeriod} />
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
