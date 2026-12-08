import { usePricing } from "../../api/adminCatalog";
import type { Journal } from "../../api/types";
import { formatLongDay } from "../lib/time";
import { SidePanel } from "../ui/SidePanel";
import { QueryView } from "../ui/states";
import { BookingDetails } from "./BookingDetails";
import { NewBookingForm } from "./NewBookingForm";

export type PanelState = { kind: "booking"; id: number } | { kind: "new" } | null;

interface JournalPanelProps {
  journal: Journal;
  state: PanelState;
  onChange: (state: PanelState) => void;
}

function NewBookingPanel({ journal, onChange }: Omit<JournalPanelProps, "state">) {
  const pricing = usePricing();
  return (
    <SidePanel
      title="Новая запись"
      onClose={() => {
        onChange(null);
      }}
    >
      <p className="panel__lead">{formatLongDay(journal.date)}</p>
      <QueryView query={pricing} loading="Загружаем услуги…">
        {(data) => (
          <NewBookingForm
            date={journal.date}
            barbers={journal.barbers}
            pricing={data}
            onCreated={(booking) => {
              onChange({ kind: "booking", id: booking.id });
            }}
          />
        )}
      </QueryView>
    </SidePanel>
  );
}

export function JournalPanel({ journal, state, onChange }: JournalPanelProps) {
  if (state === null) return null;
  if (state.kind === "new") return <NewBookingPanel journal={journal} onChange={onChange} />;
  const booking = journal.bookings.find((b) => b.id === state.id);
  if (!booking) return null;
  return (
    <SidePanel
      title="Запись"
      onClose={() => {
        onChange(null);
      }}
    >
      <BookingDetails booking={booking} />
    </SidePanel>
  );
}
