import type { Stats } from "../../api/types";
import { CHANNEL_LABEL } from "../../shared/format";
import { Figures } from "./Figures";
import { HBarChart } from "./HBarChart";
import { RevenueChart } from "./RevenueChart";
import { formatPercent, highlightDay, rangeLength } from "./summary";
import { TopServices } from "./TopServices";

export function StatsView({ stats, today }: { stats: Stats; today: string }) {
  const days = rangeLength(stats.date_from, stats.date_to);
  const channels = [...stats.channels].sort((a, b) => b.count - a.count);
  return (
    <>
      <Figures stats={stats} days={days} />
      <div className="charts">
        <RevenueChart
          byDay={stats.revenue.by_day}
          highlight={highlightDay(stats.revenue.by_day, today)}
        />
        <HBarChart
          title="Загрузка мастеров, %"
          columns={["Мастер", "Загрузка, %"]}
          max={Math.max(100, ...stats.utilization.map((u) => u.percent))}
          bars={stats.utilization.map((u) => ({
            key: String(u.barber.id),
            label: u.barber.name,
            value: u.percent,
            display: formatPercent(Math.round(u.percent)),
          }))}
        />
        <HBarChart
          title="Записи по каналам"
          columns={["Канал", "Записей"]}
          bars={channels.map((c) => ({
            key: c.channel,
            label: CHANNEL_LABEL[c.channel],
            value: c.count,
            display: String(c.count),
          }))}
        />
        <TopServices items={stats.top_services} />
      </div>
    </>
  );
}
