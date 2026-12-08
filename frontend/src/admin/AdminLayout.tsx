import { Link, NavLink, Outlet } from "react-router";

import { useLogout } from "../api/adminAuth";
import type { StaffUser } from "../api/types";
import { can, ROLE_LABEL, type Permission } from "./lib/permissions";
import "./admin.css";
import "./ui/ui.css";

const NAV: { to: string; label: string; end: boolean; permission: Permission }[] = [
  { to: "/admin", label: "Журнал", end: true, permission: "journal.view" },
  { to: "/admin/barbers", label: "Мастера", end: false, permission: "barbers.view" },
  { to: "/admin/services", label: "Услуги и цены", end: false, permission: "pricing.view" },
  { to: "/admin/stats", label: "Статистика", end: false, permission: "stats.view" },
];

function UserBlock({ user }: { user: StaffUser }) {
  const logout = useLogout();
  return (
    <div className="admin__user">
      <p className="admin__user-name">{user.name}</p>
      <p className="admin__user-role">{ROLE_LABEL[user.role]}</p>
      <button
        type="button"
        className="admin__logout"
        disabled={logout.isPending}
        onClick={() => {
          logout.mutate();
        }}
      >
        Выйти
      </button>
    </div>
  );
}

export function AdminLayout({ user }: { user: StaffUser }) {
  return (
    <div className="admin">
      <header className="admin__nav" aria-label="Админка">
        <Link to="/admin" className="admin__brand">
          БарберПлюс
        </Link>
        <nav className="admin__sections" aria-label="Разделы">
          {NAV.filter((item) => can(user.role, item.permission)).map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className="admin__link">
              {item.label}
            </NavLink>
          ))}
        </nav>
        <UserBlock user={user} />
      </header>
      <main className="admin__content">
        <Outlet />
      </main>
    </div>
  );
}
