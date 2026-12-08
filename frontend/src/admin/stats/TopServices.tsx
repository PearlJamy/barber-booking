import type { Stats } from "../../api/types";
import { formatRub } from "../lib/pricing";

export function TopServices({ items }: { items: Stats["top_services"] }) {
  return (
    <section className="chart" aria-labelledby="top-services-title">
      <h2 id="top-services-title" className="chart__title">
        Популярные услуги
      </h2>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Услуга</th>
              <th scope="col" className="table__num">
                Записей
              </th>
              <th scope="col" className="table__num">
                Выручка, ₽
              </th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.service_id}>
                <th scope="row">{item.name}</th>
                <td className="table__num num">{item.count}</td>
                <td className="table__num num">{formatRub(item.revenue)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
