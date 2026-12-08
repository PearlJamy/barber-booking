import { useEffect, useId, useRef, type ReactNode } from "react";

interface SidePanelProps {
  title: string;
  onClose: () => void;
  children: ReactNode;
}

/** Non-modal sheet on the right edge; Escape or «Закрыть» dismisses it. */
export function SidePanel({ title, onClose, children }: SidePanelProps) {
  const titleId = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, [title]);
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
    };
  }, [onClose]);
  return (
    <aside className="panel" role="dialog" aria-labelledby={titleId}>
      <header className="panel__head">
        <h2 id={titleId} ref={heading} tabIndex={-1}>
          {title}
        </h2>
        <button type="button" className="panel__close" onClick={onClose}>
          Закрыть
        </button>
      </header>
      <div className="panel__body">{children}</div>
    </aside>
  );
}
