import { useSearchParams } from "react-router";

type SetParam = (value: string | null) => void;

/** One query-string value as state: changing it pushes a history entry and keeps the others. */
export function useSearchParam(name: string): [string | null, SetParam] {
  const [params, setParams] = useSearchParams();
  const set: SetParam = (value) => {
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      if (value === null) next.delete(name);
      else next.set(name, value);
      return next;
    });
  };
  return [params.get(name), set];
}
