import type { Journal } from "../../api/types";
import { LEVEL_LABEL } from "../../shared/format";
import { hhmm } from "../lib/time";
import { BarberColumn } from "./BarberColumn";
import { ROW_PX } from "./BookingBlock";
import { hourMarks, journalFrame, nowRow, toRows, type Frame } from "./layout";

const HEAD_PX = 56;

interface JournalGridProps {
  journal: Journal;
  nowMinute: number | null;
  selectedId: number | null;
  onSelect: (id: number) => void;
}

function NowLine({ frame, minute }: { frame: Frame; minute: number }) {
  const row = nowRow(frame, minute);
  if (row === null) return null;
  return (
    <div className="jr-now" style={{ top: HEAD_PX + row * ROW_PX }} data-testid="now-line">
      <span className="jr-now__label num">{hhmm(minute)}</span>
    </div>
  );
}

function TimeAxis({ frame }: { frame: Frame }) {
  return (
    <div className="jr-axis" style={{ height: frame.rows * ROW_PX }}>
      {hourMarks(frame).map((minute) => (
        <span
          key={minute}
          className="jr-axis__tick num"
          style={{ top: toRows(frame, { start: minute, end: minute }).top * ROW_PX }}
        >
          {hhmm(minute)}
        </span>
      ))}
    </div>
  );
}

export function JournalGrid({ journal, nowMinute, selectedId, onSelect }: JournalGridProps) {
  const frame = journalFrame(journal);
  const columns = `64px repeat(${String(journal.barbers.length)}, minmax(168px, 1fr))`;
  return (
    <div className="jr-scroll">
      <div className="jr" style={{ gridTemplateColumns: columns }}>
        <div className="jr-corner" style={{ height: HEAD_PX }} />
        {journal.barbers.map((barber) => (
          <div key={barber.id} className="jr-head" style={{ height: HEAD_PX }}>
            <p className="jr-head__name">{barber.name}</p>
            <p className="jr-head__level">{LEVEL_LABEL[barber.level]}</p>
          </div>
        ))}
        <TimeAxis frame={frame} />
        {journal.barbers.map((barber) => (
          <BarberColumn
            key={barber.id}
            frame={frame}
            intervals={journal.working.find((w) => w.barber_id === barber.id)?.intervals ?? []}
            bookings={journal.bookings.filter((b) => b.barber_id === barber.id)}
            selectedId={selectedId}
            onSelect={onSelect}
          />
        ))}
        {nowMinute !== null && <NowLine frame={frame} minute={nowMinute} />}
      </div>
    </div>
  );
}
