import type { UseQueryResult } from "@tanstack/react-query";
import { useEffect, type ReactNode } from "react";

import { useSessionExpired } from "../../api/adminAuth";
import { ApiError } from "../../api/client";

export function Loading({ label }: { label: string }) {
  return (
    <p className="state state--loading" role="status">
      {label}
    </p>
  );
}

const FORBIDDEN = "Недостаточно прав для этого раздела.";
const OFFLINE = "Нет связи с сервером. Проверьте соединение.";

function errorText(error: Error): string {
  if (error instanceof ApiError) return error.status === 403 ? FORBIDDEN : error.message;
  return OFFLINE;
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  const expire = useSessionExpired();
  const unauthorized = error instanceof ApiError && error.status === 401;
  useEffect(() => {
    if (unauthorized) expire();
  }, [unauthorized, expire]);
  const forbidden = error instanceof ApiError && error.status === 403;
  return (
    <div className="state state--error" role="alert">
      <p>{errorText(error)}</p>
      {onRetry && !forbidden && (
        <button type="button" className="plate plate--compact" onClick={onRetry}>
          Повторить
        </button>
      )}
    </div>
  );
}

export function Empty({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="state state--empty">
      <p>{children}</p>
      {action}
    </div>
  );
}

interface QueryViewProps<T> {
  query: UseQueryResult<T>;
  loading: string;
  children: (data: T) => ReactNode;
}

/** Loading line, error with retry, or the content once the data is there. */
export function QueryView<T>({ query, loading, children }: QueryViewProps<T>) {
  if (query.isPending) return <Loading label={loading} />;
  if (query.isError) {
    return (
      <ErrorState
        error={query.error}
        onRetry={() => {
          void query.refetch();
        }}
      />
    );
  }
  return <>{children(query.data)}</>;
}

export function MutationError({ error }: { error: Error | null }) {
  if (!error) return null;
  return (
    <p className="form-error" role="alert">
      {error instanceof ApiError ? error.message : OFFLINE}
    </p>
  );
}
