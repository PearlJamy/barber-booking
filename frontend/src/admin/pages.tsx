function Stub({ title, empty }: { title: string; empty: string }) {
  return (
    <section>
      <h1>{title}</h1>
      <p className="admin__empty">{empty}</p>
    </section>
  );
}

export const JournalPage = () => <Stub title="Журнал" empty="Записей на этот день нет." />;
export const BarbersPage = () => <Stub title="Мастера" empty="Мастера ещё не добавлены." />;
export const ServicesPage = () => <Stub title="Услуги и цены" empty="Услуги ещё не добавлены." />;
export const StatsPage = () => <Stub title="Статистика" empty="Данных пока нет." />;
