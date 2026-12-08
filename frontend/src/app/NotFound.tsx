import { Link } from "react-router";

export function NotFound() {
  return (
    <main className="not-found">
      <h1>Такой страницы нет</h1>
      <Link className="plate" to="/">
        К записи
      </Link>
    </main>
  );
}
