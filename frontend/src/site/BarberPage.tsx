import { Link, useParams } from "react-router";

import { ApiError } from "../api/client";
import { useBarber } from "../api/public";
import { BookingPage } from "./BookingPage";
import { ErrorState } from "./ui/QueryView";

function BarberNotFound() {
  return (
    <main className="not-found">
      <h1>Такого мастера нет</h1>
      <p>Возможно, он больше не принимает. Запишитесь к другому мастеру.</p>
      <Link className="plate" to="/">
        Ко всем мастерам
      </Link>
    </main>
  );
}

export function BarberPage() {
  const { slug = "" } = useParams();
  const barber = useBarber(slug);

  if (barber.isPending) {
    return (
      <p className="state" role="status">
        Загружаем мастера…
      </p>
    );
  }
  if (barber.isError) {
    if (barber.error instanceof ApiError && barber.error.status === 404) return <BarberNotFound />;
    return <ErrorState message={barber.error.message} onRetry={() => void barber.refetch()} />;
  }
  return <BookingPage key={barber.data.id} initialBarberId={barber.data.id} />;
}
