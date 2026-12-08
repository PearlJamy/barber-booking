import type { NearestSlot } from "../../api/types";
import { dateKey } from "../../shared/format";

export function groupByDay(slots: NearestSlot[]): [string, NearestSlot[]][] {
  const groups = new Map<string, NearestSlot[]>();
  for (const slot of slots) {
    const key = dateKey(slot.start);
    groups.set(key, [...(groups.get(key) ?? []), slot]);
  }
  return [...groups.entries()];
}
