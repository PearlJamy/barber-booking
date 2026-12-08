import type { Barber } from "../../api/types";
import { formatDateTime, LEVEL_LABEL } from "../../shared/format";

function initials(name: string): string {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0))
    .join("")
    .toUpperCase();
}

interface Props {
  barber: Barber;
  selected: boolean;
  onSelect: () => void;
}

export function BarberCard({ barber, selected, onSelect }: Props) {
  return (
    <button type="button" className="plate barber-card" aria-pressed={selected} onClick={onSelect}>
      {barber.photo_url ? (
        <img className="barber-card__photo" src={barber.photo_url} alt="" />
      ) : (
        <span className="barber-card__photo barber-card__initials" aria-hidden="true">
          {initials(barber.name)}
        </span>
      )}
      <span className="barber-card__name">{barber.name}</span>{" "}
      <span className="barber-card__level">{LEVEL_LABEL[barber.level]}</span>{" "}
      <span className="barber-card__next">
        {barber.next_free_at ? (
          <>
            Ближайшее окно <time className="num">{formatDateTime(barber.next_free_at)}</time>
          </>
        ) : (
          "Нет окон на 14 дней"
        )}
      </span>
    </button>
  );
}
