import { useAdminBarbers, usePricing } from "../../api/adminCatalog";
import { Restricted } from "../auth/Restricted";
import { useCan } from "../auth/StaffContext";
import { Empty, QueryView } from "../ui/states";
import { LevelRates } from "./LevelRates";
import { Overrides } from "./Overrides";
import { PriceMatrix } from "./PriceMatrix";
import "./services.css";

function Services() {
  const pricing = usePricing();
  const barbers = useAdminBarbers();
  const editable = useCan("pricing.edit");
  return (
    <section className="page">
      <header className="page__head">
        <h1>Услуги и цены</h1>
      </header>
      <QueryView query={pricing} loading="Загружаем прайс…">
        {(data) => (
          <>
            {data.services.length === 0 ? (
              <Empty>Услуги ещё не добавлены.</Empty>
            ) : (
              <PriceMatrix services={data.services} editable={editable} />
            )}
            <LevelRates levels={data.levels} editable={editable} />
            <QueryView query={barbers} loading="Загружаем мастеров…">
              {(list) => <Overrides pricing={data} barbers={list} editable={editable} />}
            </QueryView>
          </>
        )}
      </QueryView>
    </section>
  );
}

export function ServicesPage() {
  return (
    <Restricted permission="pricing.view">
      <Services />
    </Restricted>
  );
}
