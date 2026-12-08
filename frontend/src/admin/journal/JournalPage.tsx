import { useState } from "react";
import { useSearchParams } from "react-router";

import { useJournal } from "../../api/admin";
import type { Journal } from "../../api/types";
import { useCan } from "../auth/StaffContext";
import { today as todayKey } from "../lib/time";
import { Empty, QueryView } from "../ui/states";
import { DayPicker } from "./DayPicker";
import { JournalGrid } from "./JournalGrid";
import { JournalPanel, type PanelState } from "./JournalPanel";
import { useNowMinute } from "./useNowMinute";
import "./journal.css";

const DATE = /^\d{4}-\d{2}-\d{2}$/;

function useJournalDate(today: string): [string, (date: string) => void] {
  const [params, setParams] = useSearchParams();
  const raw = params.get("date");
  const date = raw && DATE.test(raw) ? raw : today;
  const setDate = (next: string) => {
    setParams(next === today ? {} : { date: next });
  };
  return [date, setDate];
}

function JournalBody({
  journal,
  isToday,
  panel,
  onPanel,
}: {
  journal: Journal;
  isToday: boolean;
  panel: PanelState;
  onPanel: (state: PanelState) => void;
}) {
  const minute = useNowMinute(isToday);
  const selectedId = panel?.kind === "booking" ? panel.id : null;
  if (journal.barbers.length === 0)
    return <Empty>В этот день никто из мастеров не работает.</Empty>;
  return (
    <div className="journal">
      {journal.bookings.length === 0 && <p className="journal__note">Записей на этот день нет.</p>}
      <JournalGrid
        journal={journal}
        nowMinute={isToday ? minute : null}
        selectedId={selectedId}
        onSelect={(id) => {
          onPanel({ kind: "booking", id });
        }}
      />
      <JournalPanel journal={journal} state={panel} onChange={onPanel} />
    </div>
  );
}

export function JournalPage() {
  const today = todayKey();
  const [date, setDate] = useJournalDate(today);
  const journal = useJournal(date);
  const mayCreate = useCan("booking.create");
  const [panel, setPanel] = useState<PanelState>(null);
  const changeDate = (next: string) => {
    setPanel(null);
    setDate(next);
  };
  return (
    <section className="page">
      <header className="page__head">
        <h1>Журнал</h1>
        {mayCreate && (
          <button
            type="button"
            className="plate plate--primary plate--compact"
            onClick={() => {
              setPanel({ kind: "new" });
            }}
          >
            Новая запись
          </button>
        )}
      </header>
      <DayPicker date={date} today={today} onChange={changeDate} />
      <QueryView query={journal} loading="Загружаем журнал…">
        {(data) => (
          <JournalBody journal={data} isToday={date === today} panel={panel} onPanel={setPanel} />
        )}
      </QueryView>
    </section>
  );
}
