import { useId } from "react";

import { ChartTable } from "./ChartTable";
import { useWidth } from "./useWidth";
import { barPath, scaleLinear } from "./scale";

export interface HBar {
  key: string;
  label: string;
  value: number;
  display: string;
}

interface HBarChartProps {
  title: string;
  columns: [string, string];
  bars: HBar[];
  /** Scale maximum; defaults to the largest value. */
  max?: number;
}

const LABEL_W = 136;
const VALUE_W = 56;
const ROW = 32;
const BAR = 16;

export function HBarChart({ title, columns, bars, max }: HBarChartProps) {
  const titleId = useId();
  const [ref, width] = useWidth<HTMLElement>(480);
  const plotWidth = width - LABEL_W - VALUE_W;
  const x = scaleLinear(max ?? Math.max(0, ...bars.map((b) => b.value)), plotWidth);
  const height = Math.max(ROW, bars.length * ROW);
  return (
    <figure className="chart" aria-labelledby={titleId} ref={ref}>
      <figcaption id={titleId} className="chart__title">
        {title}
      </figcaption>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${String(width)} ${String(height)}`}
        role="img"
        aria-labelledby={titleId}
      >
        <line className="chart__axis" x1={LABEL_W} x2={LABEL_W} y2={height} />
        {bars.map((bar, index) => {
          const y = index * ROW;
          const w = x(bar.value);
          return (
            <g key={bar.key}>
              <title>{`${bar.label}: ${bar.display}`}</title>
              <rect className="chart__hit" y={y} width={width} height={ROW} />
              <text
                className="chart__label"
                x={LABEL_W - 8}
                y={y + ROW / 2}
                dy="0.32em"
                textAnchor="end"
              >
                {bar.label}
              </text>
              <path className="chart__bar" d={barPath(LABEL_W, y + (ROW - BAR) / 2, w, BAR)} />
              <text className="chart__value" x={LABEL_W + w + 6} y={y + ROW / 2} dy="0.32em">
                {bar.display}
              </text>
            </g>
          );
        })}
      </svg>
      <ChartTable
        caption={title}
        columns={columns}
        rows={bars.map((b) => ({ key: b.key, label: b.label, value: b.display }))}
      />
    </figure>
  );
}
