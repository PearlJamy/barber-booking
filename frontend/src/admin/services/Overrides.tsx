import { useSetOverride } from "../../api/adminCatalog";
import type { AdminBarber, Pricing } from "../../api/types";
import { formatRub } from "../lib/pricing";
import { Empty, MutationError } from "../ui/states";
import { OverrideForm } from "./OverrideForm";

interface OverridesProps {
  pricing: Pricing;
  barbers: AdminBarber[];
  editable: boolean;
}

export function Overrides({ pricing, barbers, editable }: OverridesProps) {
  const setOverride = useSetOverride();
  const barberName = (id: number) => barbers.find((b) => b.id === id)?.name ?? `#${String(id)}`;
  const serviceName = (id: number) =>
    pricing.services.find((s) => s.id === id)?.name ?? `#${String(id)}`;
  return (
    <section className="section" aria-labelledby="overrides-title">
      <h2 id="overrides-title">Персональные цены</h2>
      {pricing.overrides.length === 0 ? (
        <Empty>Персональных цен нет: все мастера работают по цене своего уровня.</Empty>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Мастер</th>
                <th scope="col">Услуга</th>
                <th scope="col" className="table__num">
                  Цена, ₽
                </th>
                {editable && (
                  <th scope="col">
                    <span className="visually-hidden">Действия</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {pricing.overrides.map((o) => (
                <tr key={`${String(o.barber_id)}-${String(o.service_id)}`}>
                  <th scope="row">{barberName(o.barber_id)}</th>
                  <td>{serviceName(o.service_id)}</td>
                  <td className="table__num num">{formatRub(o.price)}</td>
                  {editable && (
                    <td className="table__actions">
                      <button
                        type="button"
                        className="link-button"
                        disabled={setOverride.isPending}
                        aria-label={`Сбросить цену: ${barberName(o.barber_id)}, ${serviceName(o.service_id)}`}
                        onClick={() => {
                          setOverride.mutate({
                            barberId: o.barber_id,
                            serviceId: o.service_id,
                            price: null,
                          });
                        }}
                      >
                        Сбросить
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <MutationError error={setOverride.error} />
      {editable && <OverrideForm services={pricing.services} barbers={barbers} />}
    </section>
  );
}
