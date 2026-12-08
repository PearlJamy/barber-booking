import { Navigate, useLocation } from "react-router";

import { useStaffMe } from "../../api/adminAuth";
import { AdminLayout } from "../AdminLayout";
import { ErrorState, Loading } from "../ui/states";
import { StaffContext } from "./StaffContext";

export function AdminShell() {
  const me = useStaffMe();
  const location = useLocation();
  if (me.isPending) return <Loading label="Проверяем вход…" />;
  if (me.isError) {
    return (
      <ErrorState
        error={me.error}
        onRetry={() => {
          void me.refetch();
        }}
      />
    );
  }
  if (!me.data) return <Navigate to="/admin/login" replace state={{ from: location.pathname }} />;
  return (
    <StaffContext value={me.data}>
      <AdminLayout user={me.data} />
    </StaffContext>
  );
}
