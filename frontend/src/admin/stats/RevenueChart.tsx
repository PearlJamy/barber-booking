import { useId } from "react";

import type { Stats } from "../../api/types";
import { formatDay, formatPrice } from "../../shared/format";
import { formatRub } from "../lib/pricing";
import { ChartTable } from "./ChartTable";
import { useWidth } from "./useWidth";
import { bands, columnPath, labelStride, niceTicks, scaleLinear, tickLabel } from "./scale";

const H = 240;
const M = { top: 20, right: 8, bottom: 28, left: 56 };
const PLOT_H = H - M.top - M.bottom;

interface RevenueChartProps {
  byDay: Stats["revenue"]["by_day"];
  highlight: string | null;
}

interface YGridProps {
  ticks: number[];
  y: (value: number) => number;
  plotWidth: number;
}

function YGrid({ ticks, y, plotWidth }: YGridProps) {
  const top = ticks.at(-1) ?? 1;
  return (
    <>
      {ticks.map((tick) => (
        <g key={tick} transform={`translate(0,${String(PLOT_H - y(tick))})`}>
          <line className="chart__grid" x2={plotWidth} />
          <text className="chart__tick" x={-8} dy="0.32em" textAnchor="end">
            {tickLabel(tick, top)}
          </text>
        </g>
      ))}
    </>
  );
}

export function RevenueChart({ byDay, highlight }: RevenueChartProps) {
  const titleId = useId();
  const [ref, width] = useWidth<HTMLElement>(720);
  const plotWidth = width - M.left - M.right;
  const ticks = niceTicks(Math.max(0, ...byDay.map((d) => d.amount)));
  const y = scaleLinear(ticks.at(-1) ?? 1, PLOT_H);
  const layout = bands(byDay.length, plotWidth);
  const stride = labelStride(byDay.length, 10);
  return (
    <figure className="chart" aria-labelledby={titleId} ref={ref}>
      <figcaption id={titleId} className="chart__title">
        Выручка по дням, ₽
      </figcaption>
      <svg
        width={width}
        height={H}
        viewBox={`0 0 ${String(width)} ${String(H)}`}
        role="img"
        aria-labelledby={titleId}
      >
        <g transform={`translate(${String(M.left)},${String(M.top)})`}>
          <YGrid ticks={ticks} y={y} plotWidth={plotWidth} />
          {byDay.map((day, index) => {
            const h = y(day.amount);
            const x = layout.x(index);
            const current = day.date === highlight;
            return (
              <g key={day.date} data-current={current || undefined}>
                <title>{`${formatDay(day.date)}: ${formatPrice(day.amount)}`}</title>
                <rect
                  className="chart__hit"
                  x={index * layout.band}
                  width={layout.band}
                  height={PLOT_H}
                />
                <path
                  className={current ? "chart__bar chart__bar--current" : "chart__bar"}
                  d={columnPath(x, PLOT_H - h, layout.bar, h)}
                />
                {current && (
                  <text
                    className="chart__value"
                    x={x + layout.bar / 2}
                    y={PLOT_H - h - 6}
                    textAnchor="middle"
                  >
                    {formatRub(day.amount)}
                  </text>
                )}
                {index % stride === 0 && (
                  <text
                    className="chart__tick"
                    x={x + layout.bar / 2}
                    y={PLOT_H + 18}
                    textAnchor="middle"
                  >
                    {formatDay(day.date).split(", ")[1]}
                  </text>
                )}
              </g>
            );
          })}
        </g>
      </svg>
      <ChartTable
        caption="Выручка по дням"
        columns={["День", "Выручка, ₽"]}
        rows={byDay.map((d) => ({
          key: d.date,
          label: formatDay(d.date),
          value: formatRub(d.amount),
        }))}
      />
    </figure>
  );
}
