import type { ReactNode } from "react";

import { stepTitleId } from "./stepId";

interface Props {
  id: string;
  title: string;
  children: ReactNode;
}

export function Step({ id, title, children }: Props) {
  return (
    <section className="step" aria-labelledby={stepTitleId(id)}>
      <h2 id={stepTitleId(id)} className="step__title" tabIndex={-1}>
        {title}
      </h2>
      {children}
    </section>
  );
}
