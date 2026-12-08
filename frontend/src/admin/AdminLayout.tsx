import { NavLink, Outlet } from "react-router";

import "./admin.css";

const NAV = [
  { to: "/admin", label: "Журнал", end: true },
  { to: "/admin/barbers", label: "Мастера", end: false },
  { to: "/admin/services", label: "Услуги и цены", end: false },
  { to: "/admin/stats", label: "Статистика", end: false },
];

export function AdminLayout() {
  return (
    <div className="admin">
      <nav className="admin__nav" aria-label="Разделы">
        <p className="admin__brand">Админка</p>
        {NAV.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end} className="admin__link">
            {item.label}
          </NavLink>
        ))}
      </nav>
      <main className="admin__content">
        <Outlet />
      </main>
    </div>
  );
}
