import { useState } from "react";

/** Current time captured once per mount, so render stays pure. */
export function useNow(): number {
  const [now] = useState(() => Date.now());
  return now;
}
