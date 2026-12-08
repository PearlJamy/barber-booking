interface ChartTableProps {
  caption: string;
  columns: [string, string];
  rows: { key: string; label: string; value: string }[];
}

/** The chart's data as a plain table, folded under the figure. */
export function ChartTable({ caption, columns, rows }: ChartTableProps) {
  return (
    <details className="chart__table">
      <summary>Показать таблицей</summary>
      <table className="table">
        <caption className="visually-hidden">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">{columns[0]}</th>
            <th scope="col" className="table__num">
              {columns[1]}
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">{row.label}</th>
              <td className="table__num num">{row.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}
