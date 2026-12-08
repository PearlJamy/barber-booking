import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { errorMessage } from "../../api/account";

interface Props<T> {
  query: UseQueryResult<T>;
  loading: string;
  isEmpty?: (data: T) => boolean;
  empty?: ReactNode;
  children: (data: T) => ReactNode;
}

export function QueryView<T>({ query, loading, isEmpty, empty, children }: Props<T>) {
  if (query.isPending) {
    return (
      <p className="state" role="status">
        {loading}
      </p>
    );
  }
  if (query.isError) {
    return (
      <ErrorState
        message={errorMessage(query.error, "Не удалось загрузить данные.")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (isEmpty?.(query.data)) return <div className="state">{empty}</div>;
  return <>{children(query.data)}</>;
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="state state--error" role="alert">
      <p>{message}</p>
      <button type="button" className="plate" onClick={onRetry}>
        Повторить
      </button>
    </div>
  );
}
