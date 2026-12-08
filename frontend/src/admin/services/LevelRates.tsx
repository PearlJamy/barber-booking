import { useUpdateLevel } from "../../api/adminCatalog";
import type { LevelRate } from "../../api/types";
import { LEVEL_LABEL } from "../../shared/format";
import { InlineNumber } from "../ui/InlineNumber";
import { MutationError } from "../ui/states";

const factor = new Intl.NumberFormat("ru-RU", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 2,
});
const formatFactor = (value: number) => `× ${factor.format(value)}`;

export function LevelRates({ levels, editable }: { levels: LevelRate[]; editable: boolean }) {
  const update = useUpdateLevel();
  return (
    <section className="section" aria-labelledby="levels-title">
      <h2 id="levels-title">Коэффициенты уровней</h2>
      <p className="muted">
        Цена уровня = базовая цена × коэффициент, с округлением до 50 ₽. Персональная цена мастера
        важнее.
      </p>
      <dl className="levels">
        {levels.map((rate) => (
          <div key={rate.level} className="levels__item">
            <dt>{LEVEL_LABEL[rate.level]}</dt>
            <dd>
              <InlineNumber
                value={rate.multiplier}
                label={`Коэффициент: ${LEVEL_LABEL[rate.level]}`}
                format={formatFactor}
                editable={editable}
                pending={update.isPending}
                step={0.05}
                min={0.1}
                onSave={(multiplier, done) => {
                  update.mutate({ level: rate.level, multiplier }, { onSuccess: done });
                }}
              />
            </dd>
          </div>
        ))}
      </dl>
      <MutationError error={update.error} />
    </section>
  );
}
