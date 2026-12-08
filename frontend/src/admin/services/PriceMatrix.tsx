import { useUpdateService } from "../../api/adminCatalog";
import type { AdminService } from "../../api/types";
import { formatDuration, LEVEL_LABEL } from "../../shared/format";
import { formatRub, LEVELS } from "../lib/pricing";
import { InlineNumber } from "../ui/InlineNumber";
import { MutationError } from "../ui/states";

export function PriceMatrix({
  services,
  editable,
}: {
  services: AdminService[];
  editable: boolean;
}) {
  const update = useUpdateService();
  return (
    <>
      <div className="table-wrap">
        <table className="table table--matrix">
          <thead>
            <tr>
              <th scope="col">Услуга</th>
              <th scope="col" className="table__num">
                Длительность
              </th>
              <th scope="col" className="table__num">
                Базовая цена, ₽
              </th>
              {LEVELS.map((level) => (
                <th key={level} scope="col" className="table__num">
                  {LEVEL_LABEL[level]}, ₽
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {services.map((service) => (
              <tr key={service.id}>
                <th scope="row">
                  {service.name}
                  {!service.active && <span className="muted"> · скрыта</span>}
                </th>
                <td className="table__num num">{formatDuration(service.duration_min)}</td>
                <td className="table__num">
                  <InlineNumber
                    value={service.base_price}
                    label={`Базовая цена: ${service.name}`}
                    format={formatRub}
                    editable={editable}
                    pending={update.isPending}
                    step={50}
                    onSave={(base_price, done) => {
                      update.mutate({ id: service.id, patch: { base_price } }, { onSuccess: done });
                    }}
                  />
                </td>
                {LEVELS.map((level) => (
                  <td key={level} className="table__num num">
                    {formatRub(service.prices[level])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <MutationError error={update.error} />
    </>
  );
}
