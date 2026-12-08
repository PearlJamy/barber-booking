import { useEffect, useRef } from "react";

import { PhoneVerification } from "./PhoneVerification";

interface Props {
  busy: boolean;
  onVerified: (comment: string) => void;
  onBack: () => void;
}

export function Checkout({ busy, onVerified, onBack }: Props) {
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    title.current?.focus();
  }, []);

  return (
    <section className="step" aria-labelledby="checkout-title">
      <h2 id="checkout-title" className="step__title" ref={title} tabIndex={-1}>
        Подтвердите номер
      </h2>
      <p className="hint">
        Без регистрации и паролей: по этому номеру вы потом найдёте свои записи.
      </p>
      <PhoneVerification
        withComment
        requestLabel="Получить код"
        confirmLabel="Подтвердить и записаться"
        busy={busy}
        onVerified={(contact) => {
          onVerified(contact.comment);
        }}
      />
      <button type="button" className="link-button" onClick={onBack}>
        Назад к выбору времени
      </button>
    </section>
  );
}
