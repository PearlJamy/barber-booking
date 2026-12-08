import { Link } from "react-router";

import { errorMessage, useLogout, useMe, useMyBookings } from "../../api/account";
import type { Booking, Client } from "../../api/types";
import { formatPhone } from "../../shared/format";
import { useNow } from "../../shared/useNow";
import { PhoneVerification } from "../checkout/PhoneVerification";
import { QueryView } from "../ui/QueryView";
import { BookingItem } from "./BookingItem";
import { splitBookings } from "./split";

import "./my.css";

function SignIn() {
  return (
    <section className="my__section" aria-labelledby="sign-in-title">
      <h2 id="sign-in-title">Вход по номеру телефона</h2>
      <p className="hint">Укажите номер, на который записывались, — пришлём код.</p>
      <PhoneVerification
        requestLabel="Получить код"
        confirmLabel="Войти"
        onVerified={() => undefined}
      />
    </section>
  );
}

function BookingSection({ title, bookings }: { title: string; bookings: Booking[] }) {
  if (bookings.length === 0) return null;
  return (
    <section className="my__section" aria-label={title}>
      <h2>{title}</h2>
      <ul className="my__list">
        {bookings.map((booking) => (
          <BookingItem key={booking.id} booking={booking} />
        ))}
      </ul>
    </section>
  );
}

function NoBookings() {
  return (
    <>
      <p>Записей пока нет.</p>
      <Link className="plate plate--primary" to="/">
        Записаться
      </Link>
    </>
  );
}

function Account({ client }: { client: Client }) {
  const bookings = useMyBookings();
  const logout = useLogout();
  const now = useNow();
  return (
    <>
      <div className="my__account">
        <p>
          {client.name}, <span className="num">{formatPhone(client.phone)}</span>
        </p>
        <button
          type="button"
          className="plate"
          disabled={logout.isPending}
          onClick={() => {
            logout.mutate();
          }}
        >
          Выйти
        </button>
      </div>
      {logout.isError && (
        <p className="notice" role="alert">
          {errorMessage(logout.error)}
        </p>
      )}
      <QueryView
        query={bookings}
        loading="Загружаем записи…"
        isEmpty={(list) => list.length === 0}
        empty={<NoBookings />}
      >
        {(list) => {
          const { upcoming, past } = splitBookings(list, now);
          return (
            <>
              <BookingSection title="Предстоящие" bookings={upcoming} />
              <BookingSection title="Прошедшие и отменённые" bookings={past} />
            </>
          );
        }}
      </QueryView>
    </>
  );
}

export function MyBookingsPage() {
  const me = useMe();
  return (
    <main className="my">
      <h1>Мои записи</h1>
      <QueryView query={me} loading="Проверяем вход…">
        {(client) => (client ? <Account client={client} /> : <SignIn />)}
      </QueryView>
    </main>
  );
}
