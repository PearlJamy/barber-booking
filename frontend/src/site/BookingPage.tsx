import { useState } from "react";

const MODES = [
  { id: "specific_barber", label: "К своему мастеру" },
  { id: "any_barber_at_time", label: "Любой мастер", hint: "больше свободных окон" },
  { id: "any_slot_in_range", label: "Ближайшее окно" },
] as const;

type ModeId = (typeof MODES)[number]["id"];

export function BookingPage() {
  const [mode, setMode] = useState<ModeId>("specific_barber");

  return (
    <main className="booking">
      <section className="booking__flow" aria-labelledby="booking-title">
        <h1 id="booking-title">Записаться</h1>
        <div className="booking__modes" role="group" aria-label="Как записаться">
          {MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              className="plate"
              aria-pressed={mode === m.id}
              onClick={() => {
                setMode(m.id);
              }}
            >
              {m.label}
            </button>
          ))}
        </div>
        <p className="booking__placeholder">Здесь появится выбор мастера, услуги и времени.</p>
      </section>
      <aside className="booking__summary" aria-label="Ваша запись">
        <h2>Ваша запись</h2>
        <p className="booking__placeholder">Пока ничего не выбрано.</p>
        <button type="button" className="plate plate--primary" disabled>
          Записаться
        </button>
      </aside>
    </main>
  );
}
