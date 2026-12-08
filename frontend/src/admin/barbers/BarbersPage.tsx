import { useAdminBarbers } from "../../api/adminCatalog";
import type { AdminBarber } from "../../api/types";
import { useSearchParam } from "../../shared/useSearchParam";
import { Restricted } from "../auth/Restricted";
import { useCan } from "../auth/StaffContext";
import { SidePanel } from "../ui/SidePanel";
import { Empty, QueryView } from "../ui/states";
import { BarberForm } from "./BarberForm";
import { BarbersTable } from "./BarbersTable";

type Editing = { barber: AdminBarber | null } | null;

/** The edit panel lives in `?edit=new|<barber id>` so back/forward and reload keep it. */
function useEditing(barbers: AdminBarber[] | undefined, mayEdit: boolean) {
  const [raw, setRaw] = useSearchParam("edit");
  let editing: Editing = null;
  if (mayEdit && raw === "new") editing = { barber: null };
  else if (mayEdit && raw) {
    const barber = barbers?.find((b) => String(b.id) === raw);
    if (barber) editing = { barber };
  }
  const setEditing = (next: Editing) => {
    if (next === null) setRaw(null);
    else setRaw(next.barber ? String(next.barber.id) : "new");
  };
  return [editing, setEditing] as const;
}

function Barbers() {
  const barbers = useAdminBarbers();
  const mayEdit = useCan("barbers.edit");
  const [editing, setEditing] = useEditing(barbers.data, mayEdit);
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
