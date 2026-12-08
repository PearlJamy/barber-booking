import type { Journal, JournalBooking } from "../../api/types";
import { hourMarks, journalFrame, nowRow, offSpans, placeBookings, toRows } from "./layout";

const D = "2026-12-10";
const iso = (time: string) => `${D}T${time}:00+03:00`;

function booking(id: number, from: string, to: string): JournalBooking {
  return {
    id,
    barber_id: 1,
    start: iso(from),
    end: iso(to),
    status: "confirmed",
    channel: "web",
    client: { id: 1, name: "К", phone: "+79990000000" },
    service: { id: 1, name: "С" },
    price: 1000,
    comment: "",
  };
}

const journal = (over: Partial<Journal>): Journal => ({
  date: D,
  barbers: [],
  working: [],
  bookings: [],
  ...over,
});

describe("journalFrame", () => {
  it("covers shifts and bookings in whole hours", () => {
    const frame = journalFrame(
      journal({
        working: [{ barber_id: 1, intervals: [{ start: iso("10:30"), end: iso("19:00") }] }],
        bookings: [booking(1, "19:15", "20:10")],
      }),
    );
    expect(frame).toEqual({ start: 600, end: 21 * 60, rows: 44 });
  });

  it("accepts bare HH:MM intervals and falls back to shop hours", () => {
    expect(
      journalFrame(
        journal({ working: [{ barber_id: 1, intervals: [{ start: "09:00", end: "12:00" }] }] }),
      ),
    ).toMatchObject({ start: 540, end: 720 });
    expect(journalFrame(journal({}))).toEqual({ start: 600, end: 1320, rows: 48 });
  });
});

describe("offSpans", () => {
  const frame = { start: 600, end: 1200 };

  it("shades time outside shifts", () => {
    expect(
      offSpans(frame, [
        { start: "11:00", end: "14:00" },
        { start: "15:00", end: "18:00" },
      ]),
    ).toEqual([
      { start: 600, end: 660 },
      { start: 840, end: 900 },
      { start: 1080, end: 1200 },
    ]);
  });

  it("shades the whole day without shifts and nothing for a full shift", () => {
    expect(offSpans(frame, [])).toEqual([frame]);
    expect(offSpans(frame, [{ start: "10:00", end: "20:00" }])).toEqual([]);
  });
});

describe("placeBookings", () => {
  const frame = { start: 600, end: 1200 };

  it("converts times to 15-minute rows", () => {
    const [placed] = placeBookings(frame, [booking(1, "11:00", "11:45")]);
    expect(placed).toMatchObject({ top: 4, span: 3, lane: 0, lanes: 1 });
  });

  it("puts overlapping bookings side by side", () => {
    const placed = placeBookings(frame, [
      booking(2, "11:30", "12:00"),
      booking(1, "11:00", "12:00"),
      booking(3, "12:00", "12:30"),
    ]);
    expect(placed.map((p) => [p.booking.id, p.lane, p.lanes])).toEqual([
      [1, 0, 2],
      [2, 1, 2],
      [3, 0, 1],
    ]);
  });

  it("reuses a free lane inside a cluster", () => {
    const placed = placeBookings(frame, [
      booking(1, "11:00", "13:00"),
      booking(2, "11:00", "11:30"),
      booking(3, "12:00", "12:30"),
    ]);
    expect(placed.map((p) => p.lane)).toEqual([0, 1, 1]);
  });
});

describe("rows and marks", () => {
  const frame = { start: 600, end: 780 };

  it("places the current minute only inside the frame", () => {
    expect(nowRow(frame, 630)).toBe(2);
    expect(nowRow(frame, 500)).toBeNull();
    expect(nowRow(frame, 800)).toBeNull();
  });

  it("lists hour marks and row offsets", () => {
    expect(hourMarks(frame)).toEqual([600, 660, 720]);
    expect(toRows(frame, { start: 615, end: 660 })).toEqual({ top: 1, span: 3 });
  });
});
