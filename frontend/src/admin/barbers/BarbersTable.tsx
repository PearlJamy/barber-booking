import { Link } from "react-router";

import type { AdminBarber } from "../../api/types";
import { LEVEL_LABEL } from "../../shared/format";

interface BarbersTableProps {
  barbers: AdminBarber[];
  onEdit: ((barber: AdminBarber) => void) | null;
}

export function BarbersTable({ barbers, onEdit }: BarbersTableProps) {
  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            <th scope="col">Мастер</th>
            <th scope="col">Уровень</th>
            <th scope="col">Статус</th>
            <th scope="col">
              <span className="visually-hidden">Действия</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {barbers.map((barber) => (
            <tr key={barber.id}>
              <th scope="row">{barber.name}</th>
              <td>{LEVEL_LABEL[barber.level]}</td>
              <td>{barber.active ? "работает" : "скрыт с сайта"}</td>
              <td className="table__actions">
                <Link to={`/admin/barbers/${String(barber.id)}`}>Расписание</Link>
                {onEdit && (
                  <button
                    type="button"
                    className="link-button"
                    aria-label={`Изменить: ${barber.name}`}
                    onClick={() => {
                      onEdit(barber);
                    }}
                  >
                    Изменить
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
