import { useEffect, useState } from "react";

import { nowMinute } from "../lib/time";

/** Current minute of the shop day, refreshed every 30 seconds while `active`. */
export function useNowMinute(active: boolean): number {
  const [minute, setMinute] = useState(nowMinute);
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => {
      setMinute(nowMinute());
    }, 30_000);
    return () => {
      window.clearInterval(timer);
    };
  }, [active]);
  return minute;
}
