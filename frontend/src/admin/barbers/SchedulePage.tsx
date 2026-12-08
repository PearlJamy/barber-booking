import { Link, useParams } from "react-router";

import { useAdminBarbers, useSchedule } from "../../api/adminCatalog";
import { LEVEL_LABEL } from "../../shared/format";
import { Restricted } from "../auth/Restricted";
import { useCan } from "../auth/StaffContext";
import { today } from "../lib/time";
import { QueryView } from "../ui/states";
import { ExceptionForm } from "./ExceptionForm";
import { ExceptionsTable } from "./ExceptionsTable";
import { WeeklyEditor } from "./WeeklyEditor";

function BarberTitle({ barberId }: { barberId: number }) {
  const barbers = useAdminBarbers();
  const barber = barbers.data?.find((b) => b.id === barberId);
  return (
    <header className="page__head">
      <div>
        <Link to="/admin/barbers" className="back-link">
          ← Все мастера
        </Link>
        <h1>{barber ? `Расписание: ${barber.name}` : "Расписание"}</h1>
        {barber && <p className="muted">{LEVEL_LABEL[barber.level]}</p>}
      </div>
    </header>
  );
}

function Schedule({ barberId }: { barberId: number }) {
  const schedule = useSchedule(barberId);
  const editable = useCan("schedule.edit");
  return (
    <section className="page">
      <BarberTitle barberId={barberId} />
      <QueryView query={schedule} loading="Загружаем расписание…">
        {(data) => (
          <>
            <WeeklyEditor barberId={barberId} weekly={data.weekly} editable={editable} />
            <section className="section" aria-labelledby="exceptions-title">
              <h2 id="exceptions-title">Исключения</h2>
              <ExceptionsTable barberId={barberId} items={data.exceptions} editable={editable} />
              {editable && <ExceptionForm barberId={barberId} today={today()} />}
            </section>
          </>
        )}
      </QueryView>
    </section>
  );
}

export function SchedulePage() {
  const barberId = Number(useParams().barberId);
  return (
    <Restricted permission="barbers.view">
      {Number.isInteger(barberId) ? (
        <Schedule key={barberId} barberId={barberId} />
      ) : (
        <p className="state state--empty">Такого мастера нет.</p>
      )}
    </Restricted>
  );
}
