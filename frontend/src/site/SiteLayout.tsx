import { Link, Outlet } from "react-router";

import "./site.css";

export function SiteLayout() {
  return (
    <div className="site">
      <header className="site__header">
        <Link to="/" className="site__brand">
          Барбершоп
        </Link>
        <p className="site__contact">
          Пн–Вс <span className="num">10:00–22:00</span>
        </p>
      </header>
      <Outlet />
    </div>
  );
}
