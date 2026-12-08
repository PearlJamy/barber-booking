import { Link, NavLink, Outlet } from "react-router";

import { useShop } from "../api/public";

import "./site.css";
import "./ui/ui.css";

function ShopContact() {
  const shop = useShop();
  if (!shop.data) return null;
  const { address, metro, opens_at, closes_at } = shop.data;
  return (
    <p className="site__contact">
      {`${address}, м. ${metro} · `}
      <span className="num">{`${opens_at}–${closes_at}`}</span>
    </p>
  );
}

export function SiteLayout() {
  return (
    <div className="site">
      <header className="site__header">
        <Link to="/" className="site__brand">
          БарберПлюс
        </Link>
        <ShopContact />
        <nav aria-label="Сайт">
          <NavLink to="/my" className="site__link">
            Мои записи
          </NavLink>
        </nav>
      </header>
      <Outlet />
    </div>
  );
}
