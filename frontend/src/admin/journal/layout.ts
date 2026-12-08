import type { Journal, JournalBooking } from "../../api/types";
import { minuteOfDay } from "../lib/time";

export const STEP_MIN = 15;
const HOUR = 60;
const DEFAULT_FRAME: Span = { start: 10 * HOUR, end: 22 * HOUR };

export interface Span {
  start: number;
  end: number;
}

export interface Frame extends Span {
  rows: number;
}

export interface PlacedBooking {
  booking: JournalBooking;
  /** Offset from the frame start and length, both in 15-minute rows. */
  top: number;
  span: number;
  lane: number;
  lanes: number;
}

const toSpan = (item: { start: string; end: string }): Span => ({
  start: minuteOfDay(item.start),
  end: minuteOfDay(item.end),
});

/** Visible hours of the day: whole hours covering every shift and booking. */
export function journalFrame(journal: Journal): Frame {
  const spans = [
    ...journal.working.flatMap((w) => w.intervals.map(toSpan)),
    ...journal.bookings.map(toSpan),
  ];
  const first = spans.length ? Math.min(...spans.map((s) => s.start)) : DEFAULT_FRAME.start;
  const last = spans.length ? Math.max(...spans.map((s) => s.end)) : DEFAULT_FRAME.end;
  const start = Math.floor(first / HOUR) * HOUR;
  const end = Math.max(Math.ceil(last / HOUR) * HOUR, start + HOUR);
  return { start, end, rows: (end - start) / STEP_MIN };
}

/** Parts of the frame outside the given working intervals. */
export function offSpans(frame: Span, intervals: { start: string; end: string }[]): Span[] {
  const working = intervals.map(toSpan).sort((a, b) => a.start - b.start);
  const off: Span[] = [];
  let cursor = frame.start;
  for (const span of working) {
    if (span.start > cursor) off.push({ start: cursor, end: Math.min(span.start, frame.end) });
    cursor = Math.max(cursor, span.end);
  }
  if (cursor < frame.end) off.push({ start: cursor, end: frame.end });
  return off.filter((span) => span.end > span.start);
}

export function toRows(frame: Span, span: Span): { top: number; span: number } {
  return { top: (span.start - frame.start) / STEP_MIN, span: (span.end - span.start) / STEP_MIN };
}

/** Positions one barber's bookings; overlapping ones share the column side by side. */
export function placeBookings(frame: Span, bookings: JournalBooking[]): PlacedBooking[] {
  const sorted = [...bookings].sort((a, b) => minuteOfDay(a.start) - minuteOfDay(b.start));
  const placed: PlacedBooking[] = [];
  let cluster: PlacedBooking[] = [];
  let laneEnds: number[] = [];
  let clusterEnd = -1;
  const closeCluster = () => {
    for (const item of cluster) item.lanes = laneEnds.length;
    cluster = [];
    laneEnds = [];
  };
  for (const booking of sorted) {
    const span = toSpan(booking);
    if (span.start >= clusterEnd) closeCluster();
    let lane = laneEnds.findIndex((end) => end <= span.start);
    if (lane === -1) lane = laneEnds.length;
    laneEnds[lane] = span.end;
    clusterEnd = Math.max(clusterEnd, span.end);
    const item = { booking, ...toRows(frame, span), lane, lanes: 1 };
    cluster.push(item);
    placed.push(item);
  }
  closeCluster();
  return placed;
}

/** Offset of the current minute in rows, or null outside the frame. */
export function nowRow(frame: Span, minute: number): number | null {
  if (minute < frame.start || minute > frame.end) return null;
  return (minute - frame.start) / STEP_MIN;
}

export function hourMarks(frame: Span): number[] {
  const marks: number[] = [];
  for (let m = frame.start; m < frame.end; m += HOUR) marks.push(m);
  return marks;
}
