const NICE = [1, 2, 2.5, 5, 10];

/** Round tick step so that about `count` steps cover `max`. */
export function niceStep(max: number, count: number): number {
  if (max <= 0) return 1;
  const raw = max / count;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const factor = NICE.find((n) => n * magnitude >= raw) ?? 10;
  return factor * magnitude;
}

/** Ticks from zero to the first round value at or above `max`. */
export function niceTicks(max: number, count = 4): number[] {
  const step = niceStep(max, count);
  const top = Math.max(step, Math.ceil(max / step) * step);
  const ticks: number[] = [];
  for (let value = 0; value <= top + step / 2; value += step) ticks.push(value);
  return ticks;
}

export function scaleLinear(max: number, length: number): (value: number) => number {
  return (value) => (max > 0 ? (Math.max(0, value) / max) * length : 0);
}

export interface Bands {
  band: number;
  bar: number;
  /** Left edge of the bar for item `index`. */
  x: (index: number) => number;
}

/** Equal bands across `width`; bars stay thin and centred, with air between them. */
export function bands(count: number, width: number, maxBar = 24, minGap = 2): Bands {
  const band = count > 0 ? width / count : width;
  const bar = Math.max(1, Math.min(maxBar, band * 0.7, band - minGap));
  return { band, bar, x: (index) => index * band + (band - bar) / 2 };
}

/** Every n-th label so that at most `max` labels fit. */
export function labelStride(count: number, max: number): number {
  return Math.max(1, Math.ceil(count / max));
}

/** Relative change in percent, or null when there is nothing to compare with. */
export function deltaPercent(current: number, previous: number): number | null {
  if (previous <= 0) return null;
  return Math.round(((current - previous) / previous) * 100);
}

const compact = new Intl.NumberFormat("ru-RU", { notation: "compact", maximumFractionDigits: 1 });
const full = new Intl.NumberFormat("ru-RU");

/** Axis tick text: in full below 10 000, compact above. */
export function tickLabel(value: number, top: number): string {
  return top >= 10_000 ? compact.format(value) : full.format(value);
}

/** Column with a rounded data end on top and a square foot on the baseline. */
export function columnPath(
  x: number,
  y: number,
  width: number,
  height: number,
  radius = 4,
): string {
  if (height <= 0) return "";
  const r = Math.min(radius, width / 2, height);
  const bottom = y + height;
  return [
    `M${fmt(x)},${fmt(bottom)}`,
    `V${fmt(y + r)}`,
    `Q${fmt(x)},${fmt(y)} ${fmt(x + r)},${fmt(y)}`,
    `H${fmt(x + width - r)}`,
    `Q${fmt(x + width)},${fmt(y)} ${fmt(x + width)},${fmt(y + r)}`,
    `V${fmt(bottom)}`,
    "Z",
  ].join(" ");
}

/** Horizontal bar with the rounded data end on the right. */
export function barPath(x: number, y: number, width: number, height: number, radius = 4): string {
  if (width <= 0) return "";
  const r = Math.min(radius, height / 2, width);
  const right = x + width;
  return [
    `M${fmt(x)},${fmt(y)}`,
    `H${fmt(right - r)}`,
    `Q${fmt(right)},${fmt(y)} ${fmt(right)},${fmt(y + r)}`,
    `V${fmt(y + height - r)}`,
    `Q${fmt(right)},${fmt(y + height)} ${fmt(right - r)},${fmt(y + height)}`,
    `H${fmt(x)}`,
    "Z",
  ].join(" ");
}

function fmt(n: number): string {
  return String(Math.round(n * 100) / 100);
}
