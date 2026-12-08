import { useEffect, useRef } from "react";

import { stepTitleId } from "./stepId";

/** Moves focus to the first step that appeared after a choice, but not on mode switches. */
export function useStepFocus(mode: string, steps: readonly string[]): void {
  const previous = useRef({ mode, count: steps.length });

  useEffect(() => {
    const before = previous.current;
    previous.current = { mode, count: steps.length };
    if (before.mode !== mode || steps.length <= before.count) return;
    const target = steps[before.count];
    if (target) document.getElementById(stepTitleId(target))?.focus();
  }, [mode, steps]);
}
