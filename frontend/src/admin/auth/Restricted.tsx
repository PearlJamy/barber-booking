import type { ReactNode } from "react";
import { Link } from "react-router";

import type { Permission } from "../lib/permissions";
import { useCan } from "./StaffContext";

export function Restricted({
  permission,
  children,
}: {
  permission: Permission;
  children: ReactNode;
}) {
  if (useCan(permission)) return <>{children}</>;
  return (
    <section className="page">
      <h1>Нет доступа</h1>
      <div className="state state--empty">
        <p>Этот раздел недоступен для вашей роли.</p>
        <Link className="plate plate--compact" to="/admin">
          Открыть журнал
        </Link>
      </div>
    </section>
  );
}
