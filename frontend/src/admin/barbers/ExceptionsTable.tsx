import { useDeleteException } from "../../api/adminCatalog";
import type { ScheduleException } from "../../api/types";
import { Empty, MutationError } from "../ui/states";
import { formatDates, formatHours, KIND_LABEL } from "./exceptions";

interface ExceptionsTableProps {
  barberId: number;
  items: ScheduleException[];
  editable: boolean;
}

export function ExceptionsTable({ barberId, items, editable }: ExceptionsTableProps) {
  const remove = useDeleteException(barberId);
  if (items.length === 0) return <Empty>Исключений нет: мастер работает по шаблону недели.</Empty>;
  return (
    <>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Тип</th>
              <th scope="col">Даты</th>
              <th scope="col">Время</th>
              <th scope="col">Заметка</th>
              {editable && (
                <th scope="col">
                  <span className="visually-hidden">Действия</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <th scope="row">{KIND_LABEL[item.kind]}</th>
                <td className="num">{formatDates(item)}</td>
                <td className="num">{formatHours(item)}</td>
                <td>{item.note || "—"}</td>
                {editable && (
                  <td className="table__actions">
                    <button
                      type="button"
                      className="link-button link-button--danger"
                      aria-label={`Удалить: ${KIND_LABEL[item.kind]}, ${formatDates(item)}`}
                      disabled={remove.isPending}
                      onClick={() => {
                        remove.mutate(item.id);
                      }}
                    >
                      Удалить
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <MutationError error={remove.error} />
    </>
  );
}
