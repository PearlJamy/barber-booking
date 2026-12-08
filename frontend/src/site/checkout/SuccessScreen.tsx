import { useEffect, useRef } from "react";
import { Link } from "react-router";

import { icsUrl } from "../../api/account";
import { useShop } from "../../api/public";
import type { Booking } from "../../api/types";
import {
  dateKey,
  formatDay,
  formatDuration,
  formatPrice,
  formatTime,
  LEVEL_LABEL,
} from "../../shared/format";

interface Props {
  booking: Booking;
  onAgain: () => void;
}

export function SuccessScreen({ booking, onAgain }: Props) {
  const shop = useShop();
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    title.current?.focus();
  }, []);

  return (
    <main className="success">
      <p className="success__lead">Вы записаны</p>
      <h1 className="success__time num" ref={title} tabIndex={-1}>
        {`${formatDay(dateKey(booking.start))}, ${formatTime(booking.start)}`}
      </h1>
      <dl className="success__details">
        <dt>Мастер</dt>
        <dd>{`${booking.barber.name}, ${LEVEL_LABEL[booking.barber.level]}`}</dd>
        <dt>Услуга</dt>
        <dd>
          {booking.service.name},{" "}
          <span className="num">{formatDuration(booking.service.duration_min)}</span>
        </dd>
        <dt>Стоимость</dt>
        <dd className="num">{formatPrice(booking.price)}</dd>
        {shop.data && (
          <>
            <dt>Адрес</dt>
            <dd>{`${shop.data.address}, м. ${shop.data.metro}`}</dd>
          </>
        )}
      </dl>
      <div className="success__actions">
        <a className="plate plate--primary" href={icsUrl(booking.id)} download>
          Добавить в календарь
        </a>
        <Link className="plate" to="/my">
          Мои записи
        </Link>
        <button type="button" className="link-button" onClick={onAgain}>
          Записаться ещё раз
        </button>
      </div>
    </main>
  );
}
