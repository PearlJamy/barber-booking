import { useState } from "react";

import { useAdminBarbers } from "../../api/adminCatalog";
import type { AdminBarber } from "../../api/types";
import { Restricted } from "../auth/Restricted";
import { useCan } from "../auth/StaffContext";
import { SidePanel } from "../ui/SidePanel";
import { Empty, QueryView } from "../ui/states";
import { BarberForm } from "./BarberForm";
import { BarbersTable } from "./BarbersTable";

type Editing = { barber: AdminBarber | null } | null;

function Barbers() {
  const barbers = useAdminBarbers();
  const mayEdit = useCan("barbers.edit");
  const [editing, setEditing] = useState<Editing>(null);
  const close = () => {
    setEditing(null);
  };
  const addButton = mayEdit && (
    <button
      type="button"
      className="plate plate--primary plate--compact"
      onClick={() => {
        setEditing({ barber: null });
      }}
    >
      Добавить мастера
    </button>
  );
  return (
    <section className="page">
      <header className="page__head">
        <h1>Мастера</h1>
        {addButton}
      </header>
      <QueryView query={barbers} loading="Загружаем мастеров…">
        {(list) =>
          list.length === 0 ? (
            <Empty>Мастера ещё не добавлены.</Empty>
          ) : (
            <BarbersTable
              barbers={list}
              onEdit={
                mayEdit
                  ? (barber) => {
                      setEditing({ barber });
                    }
                  : null
              }
            />
          )
        }
      </QueryView>
      {editing && (
        <SidePanel title={editing.barber ? editing.barber.name : "Новый мастер"} onClose={close}>
          <BarberForm key={editing.barber?.id ?? "new"} barber={editing.barber} onDone={close} />
        </SidePanel>
      )}
    </section>
  );
}

export function BarbersPage() {
  return (
    <Restricted permission="barbers.view">
      <Barbers />
    </Restricted>
  );
}
